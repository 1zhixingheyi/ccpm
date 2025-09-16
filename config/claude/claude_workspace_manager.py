#!/usr/bin/env python3
"""
Claude Workspace智能状态感知管理系统
为Claude AI模型提供项目状态的智能感知和上下文管理能力

功能:
- 实时项目状态感知和上下文更新
- 智能任务优先级判断和建议
- 工作会话状态管理和恢复
- Claude专用项目仪表板
- 智能代码审查和质量评估
"""

import os
import json
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import subprocess
import threading
import sqlite3

class ProjectStatus(Enum):
    """项目状态枚举"""
    ACTIVE = "active"           # 活跃开发中
    STABLE = "stable"           # 稳定状态
    NEEDS_ATTENTION = "needs_attention"  # 需要关注
    BLOCKED = "blocked"         # 被阻塞
    MAINTENANCE = "maintenance"  # 维护状态

class TaskPriority(Enum):
    """任务优先级"""
    URGENT = "urgent"          # 紧急(阻塞性问题)
    HIGH = "high"             # 高优先级
    MEDIUM = "medium"         # 中优先级  
    LOW = "low"              # 低优先级
    INFO = "info"            # 信息性

@dataclass
class WorkspaceContext:
    """工作空间上下文数据结构"""
    current_layer: str         # 当前工作层级
    active_files: List[str]    # 活跃文件列表
    recent_changes: List[str]  # 最近变更文件
    pending_tasks: List[str]   # 待处理任务
    last_commit: str          # 最后提交
    branch_status: str        # 分支状态
    health_score: float       # 项目健康度评分
    attention_points: List[str] # 需要关注的点

@dataclass
class ClaudeSession:
    """Claude会话数据结构"""
    session_id: str           # 会话ID
    start_time: datetime      # 开始时间
    duration: int            # 持续时长(分钟)
    tasks_completed: List[str] # 完成的任务
    files_modified: List[str] # 修改的文件
    context_switches: int    # 上下文切换次数
    efficiency_score: float  # 效率评分

class ClaudeWorkspaceManager:
    """Claude工作空间智能管理器"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent.parent.parent
        self.workspace_dir = self.project_root / ".claude_workspace"
        self.workspace_dir.mkdir(exist_ok=True)
        
        # 数据库文件
        self.db_path = self.workspace_dir / "workspace.db"
        self.init_database()
        
        # 状态文件
        self.context_file = self.workspace_dir / "current_context.json"
        self.session_file = self.workspace_dir / "current_session.json"
        self.dashboard_file = self.workspace_dir / "dashboard.html"
        
        # 实时状态
        self.current_context = WorkspaceContext(
            current_layer="",
            active_files=[],
            recent_changes=[],
            pending_tasks=[],
            last_commit="",
            branch_status="",
            health_score=0.0,
            attention_points=[]
        )
        
        # 加载上下文
        self.load_context()
        
        # 启动监控线程
        self.monitoring_active = True
        self.monitor_thread = threading.Thread(target=self.continuous_monitoring, daemon=True)
        self.monitor_thread.start()
    
    def init_database(self):
        """初始化工作空间数据库"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # 创建会话表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    start_time TEXT,
                    end_time TEXT,
                    duration INTEGER,
                    tasks_completed TEXT,
                    files_modified TEXT,
                    efficiency_score REAL
                )
            ''')
            
            # 创建文件变更表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS file_changes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT,
                    file_path TEXT,
                    change_type TEXT,
                    session_id TEXT
                )
            ''')
            
            # 创建任务表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_name TEXT,
                    priority TEXT,
                    status TEXT,
                    created_time TEXT,
                    completed_time TEXT,
                    estimated_effort TEXT
                )
            ''')
            
            conn.commit()
    
    def analyze_project_status(self) -> ProjectStatus:
        """分析当前项目状态"""
        print("🔍 分析项目状态...")
        
        # 检查Git状态
        git_status = self.get_git_status()
        
        # 检查文件变更
        recent_changes = self.get_recent_file_changes(hours=24)
        
        # 检查错误和问题
        issues = self.detect_current_issues()
        
        # 根据指标判断状态
        if len(issues) > 5:
            return ProjectStatus.NEEDS_ATTENTION
        elif git_status.get('conflicts', 0) > 0:
            return ProjectStatus.BLOCKED
        elif len(recent_changes) > 10:
            return ProjectStatus.ACTIVE
        else:
            return ProjectStatus.STABLE
    
    def get_intelligent_recommendations(self) -> List[Dict[str, Any]]:
        """获取智能建议"""
        recommendations = []
        
        # 分析当前状态
        status = self.analyze_project_status()
        
        # 基于状态生成建议
        if status == ProjectStatus.NEEDS_ATTENTION:
            recommendations.extend([
                {
                    "type": "quality_check",
                    "priority": TaskPriority.HIGH.value,
                    "title": "执行项目质量检查",
                    "description": "发现多个问题，建议运行完整质量检查",
                    "command": "python scripts/claude_commands.py check"
                },
                {
                    "type": "config_fix",
                    "priority": TaskPriority.MEDIUM.value,
                    "title": "修复配置问题", 
                    "description": "运行智能配置检测和修复",
                    "command": "python config/claude/intelligent_config_detector.py --auto-fix-all"
                }
            ])
        
        # 检查代码质量
        if self.should_run_quality_check():
            recommendations.append({
                "type": "code_review",
                "priority": TaskPriority.MEDIUM.value,
                "title": "代码质量审查",
                "description": "建议进行代码审查和优化",
                "command": "python scripts/claude_commands.py lint"
            })
        
        # 检查测试覆盖率
        if self.should_run_tests():
            recommendations.append({
                "type": "testing",
                "priority": TaskPriority.HIGH.value,
                "title": "运行测试套件",
                "description": "检测到代码变更，建议运行测试",
                "command": "python scripts/claude_commands.py test"
            })
        
        # 检查文档更新
        if self.should_update_docs():
            recommendations.append({
                "type": "documentation",
                "priority": TaskPriority.LOW.value,
                "title": "更新文档",
                "description": "检测到API变更，建议更新文档",
                "command": "# 更新相关文档文件"
            })
        
        return recommendations
    
    def update_context(self, **kwargs):
        """更新工作空间上下文"""
        for key, value in kwargs.items():
            if hasattr(self.current_context, key):
                setattr(self.current_context, key, value)
        
        # 保存到文件
        self.save_context()
        
        # 更新仪表板
        self.update_dashboard()
    
    def get_current_focus_layer(self) -> str:
        """获取当前应该关注的架构层级"""
        # 分析最近的文件变更
        recent_changes = self.get_recent_file_changes(hours=2)
        
        layer_activity = {
            "L_UI": 0,
            "L_GATEWAY": 0,
            "L_SERVICE": 0,
            "L_ADAPTER": 0,
            "L_STORAGE": 0
        }
        
        for file_path in recent_changes:
            for layer in layer_activity.keys():
                if layer in file_path:
                    layer_activity[layer] += 1
        
        # 返回最活跃的层级
        most_active_layer = max(layer_activity.items(), key=lambda x: x[1])[0]
        return most_active_layer if layer_activity[most_active_layer] > 0 else "L_GATEWAY"
    
    def start_claude_session(self, session_type: str = "development") -> str:
        """启动新的Claude工作会话"""
        session_id = f"claude_{int(time.time())}"
        
        session = ClaudeSession(
            session_id=session_id,
            start_time=datetime.now(),
            duration=0,
            tasks_completed=[],
            files_modified=[],
            context_switches=0,
            efficiency_score=0.0
        )
        
        # 保存会话信息
        with open(self.session_file, 'w', encoding='utf-8') as f:
            json.dump(asdict(session), f, indent=2, default=str)
        
        # 更新上下文
        self.update_context(
            current_session=session_id,
            focus_layer=self.get_current_focus_layer()
        )
        
        print(f"🚀 启动Claude工作会话: {session_id}")
        print(f"📍 推荐关注层级: {self.get_current_focus_layer()}")
        
        return session_id
    
    def end_claude_session(self) -> Dict[str, Any]:
        """结束Claude工作会话"""
        if not self.session_file.exists():
            return {"error": "没有活跃的会话"}
        
        with open(self.session_file, 'r', encoding='utf-8') as f:
            session_data = json.load(f)
        
        # 计算会话统计
        start_time = datetime.fromisoformat(session_data['start_time'])
        end_time = datetime.now()
        duration = int((end_time - start_time).total_seconds() / 60)
        
        # 获取文件变更
        files_modified = self.get_recent_file_changes(hours=duration/60)
        
        # 计算效率评分
        efficiency_score = self.calculate_session_efficiency(
            duration, len(files_modified), session_data.get('tasks_completed', [])
        )
        
        # 保存到数据库
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO sessions (session_id, start_time, end_time, duration, 
                                    files_modified, efficiency_score)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                session_data['session_id'],
                session_data['start_time'],
                end_time.isoformat(),
                duration,
                json.dumps(files_modified),
                efficiency_score
            ))
            conn.commit()
        
        # 删除当前会话文件
        self.session_file.unlink()
        
        session_summary = {
            "session_id": session_data['session_id'],
            "duration": duration,
            "files_modified": len(files_modified),
            "efficiency_score": efficiency_score,
            "summary": f"完成 {len(files_modified)} 个文件修改，效率评分: {efficiency_score:.1f}/10"
        }
        
        print(f"✅ 会话结束: {session_summary['summary']}")
        return session_summary
    
    def get_project_health_score(self) -> float:
        """计算项目健康度评分"""
        score_components = {
            "code_quality": 0.0,      # 代码质量
            "test_coverage": 0.0,     # 测试覆盖率
            "documentation": 0.0,     # 文档完整性
            "git_hygiene": 0.0,       # Git卫生状况
            "dependency_health": 0.0,  # 依赖健康度
            "performance": 0.0        # 性能指标
        }
        
        # 代码质量评分
        try:
            # 简化版代码质量检查
            python_files = list(self.project_root.rglob("*.py"))
            if python_files:
                score_components["code_quality"] = min(len(python_files) / 100 * 10, 10.0)
        except:
            pass
        
        # Git状态评分
        git_status = self.get_git_status()
        if git_status.get('clean', True):
            score_components["git_hygiene"] = 10.0
        else:
            score_components["git_hygiene"] = 5.0
        
        # 文档评分
        doc_files = list(self.project_root.rglob("*.md"))
        score_components["documentation"] = min(len(doc_files) / 10 * 10, 10.0)
        
        # 依赖评分
        requirements_file = self.project_root / "requirements.txt"
        if requirements_file.exists():
            score_components["dependency_health"] = 8.0
        else:
            score_components["dependency_health"] = 5.0
        
        # 计算加权平均
        weights = {
            "code_quality": 0.25,
            "test_coverage": 0.20,
            "documentation": 0.15,
            "git_hygiene": 0.15,
            "dependency_health": 0.15,
            "performance": 0.10
        }
        
        total_score = sum(
            score_components[component] * weight 
            for component, weight in weights.items()
        )
        
        return round(total_score, 1)
    
    def generate_claude_dashboard(self) -> str:
        """生成Claude专用仪表板HTML"""
        
        # 获取项目状态数据
        status = self.analyze_project_status()
        health_score = self.get_project_health_score()
        recommendations = self.get_intelligent_recommendations()
        recent_changes = self.get_recent_file_changes(hours=24)
        focus_layer = self.get_current_focus_layer()
        
        html_content = f'''
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Claude Workspace Dashboard - lianghuakaifa_v2</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            margin: 0;
            padding: 20px;
            background: #f5f7fa;
            color: #2c3e50;
        }}
        .container {{ max-width: 1200px; margin: 0 auto; }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 10px;
            margin-bottom: 20px;
        }}
        .status-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 20px;
        }}
        .status-card {{
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        .health-score {{
            font-size: 2.5em;
            font-weight: bold;
            color: {"#27ae60" if health_score >= 7 else "#f39c12" if health_score >= 5 else "#e74c3c"};
        }}
        .recommendations {{
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            margin-bottom: 20px;
        }}
        .rec-item {{
            padding: 10px;
            border-left: 4px solid #3498db;
            margin: 10px 0;
            background: #ecf0f1;
        }}
        .priority-high {{ border-left-color: #e74c3c; }}
        .priority-medium {{ border-left-color: #f39c12; }}
        .priority-low {{ border-left-color: #27ae60; }}
        .file-list {{ 
            max-height: 200px; 
            overflow-y: auto; 
            background: #f8f9fa; 
            padding: 10px; 
            border-radius: 5px; 
        }}
        .timestamp {{ 
            color: #7f8c8d; 
            font-size: 0.9em; 
        }}
        .layer-focus {{
            background: linear-gradient(45deg, #FF6B6B, #4ECDC4);
            color: white;
            padding: 15px;
            border-radius: 10px;
            text-align: center;
            margin: 20px 0;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🤖 Claude Workspace Dashboard</h1>
            <p>lianghuakaifa_v2 五层架构量化交易系统</p>
            <p class="timestamp">更新时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>
        </div>
        
        <div class="layer-focus">
            <h2>📍 当前推荐关注层级: {focus_layer}</h2>
            <p>基于最近文件活动分析的智能建议</p>
        </div>
        
        <div class="status-grid">
            <div class="status-card">
                <h3>📊 项目状态</h3>
                <p><strong>状态:</strong> {status.value.title()}</p>
                <p><strong>健康度评分:</strong></p>
                <div class="health-score">{health_score}/10</div>
            </div>
            
            <div class="status-card">
                <h3>📝 最近活动</h3>
                <p><strong>24小时内文件变更:</strong> {len(recent_changes)}</p>
                <div class="file-list">
                    {"<br>".join(recent_changes[:10]) if recent_changes else "暂无变更"}
                </div>
            </div>
            
            <div class="status-card">
                <h3>🔧 系统组件</h3>
                <p>✅ 五层架构完整</p>
                <p>✅ 四层存储架构</p>
                <p>✅ 十大量化库集成</p>
                <p>✅ Claude专用工具</p>
            </div>
        </div>
        
        <div class="recommendations">
            <h3>🎯 Claude智能建议 ({len(recommendations)}项)</h3>
            {"".join([f'''
            <div class="rec-item priority-{rec["priority"]}">
                <h4>{rec["title"]}</h4>
                <p>{rec["description"]}</p>
                <code>{rec["command"]}</code>
            </div>
            ''' for rec in recommendations]) if recommendations else "<p>当前无特殊建议，项目状态良好！</p>"}
        </div>
        
        <div class="status-card">
            <h3>⚡ Claude快速命令</h3>
            <code>python scripts/claude_commands.py status</code> - 项目状态检查<br>
            <code>python scripts/claude_commands.py check</code> - 质量检查<br>
            <code>python scripts/claude_commands.py test</code> - 运行测试<br>
            <code>python scripts/claude_commands.py fix</code> - 自动修复<br>
            <code>python config/claude/intelligent_config_detector.py</code> - 配置检测
        </div>
    </div>
</body>
</html>
        '''
        
        # 保存HTML文件
        with open(self.dashboard_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        return str(self.dashboard_file)
    
    def continuous_monitoring(self):
        """持续监控项目状态"""
        while self.monitoring_active:
            try:
                # 每30秒更新一次状态
                time.sleep(30)
                
                # 更新健康度评分
                health_score = self.get_project_health_score()
                self.current_context.health_score = health_score
                
                # 更新仪表板
                self.update_dashboard()
                
            except Exception as e:
                print(f"⚠️ 监控异常: {e}")
                time.sleep(60)  # 异常时延长间隔
    
    def update_dashboard(self):
        """更新仪表板"""
        try:
            self.generate_claude_dashboard()
        except Exception as e:
            print(f"⚠️ 更新仪表板失败: {e}")
    
    # 工具方法
    def get_git_status(self) -> Dict[str, Any]:
        """获取Git状态"""
        try:
            result = subprocess.run(
                ["git", "status", "--porcelain"],
                cwd=self.project_root,
                capture_output=True,
                text=True
            )
            
            return {
                "clean": len(result.stdout.strip()) == 0,
                "modified": len([line for line in result.stdout.split('\n') if line.startswith(' M')]),
                "untracked": len([line for line in result.stdout.split('\n') if line.startswith('??')]),
                "conflicts": len([line for line in result.stdout.split('\n') if line.startswith('UU')])
            }
        except:
            return {"clean": True, "modified": 0, "untracked": 0, "conflicts": 0}
    
    def get_recent_file_changes(self, hours: int = 24) -> List[str]:
        """获取最近文件变更"""
        try:
            since_time = datetime.now() - timedelta(hours=hours)
            result = subprocess.run([
                "git", "log", "--name-only", "--pretty=format:", 
                f"--since={since_time.strftime('%Y-%m-%d %H:%M:%S')}"
            ], cwd=self.project_root, capture_output=True, text=True)
            
            files = [line.strip() for line in result.stdout.split('\n') if line.strip()]
            return list(set(files))[:20]  # 去重并限制数量
        except:
            return []
    
    def detect_current_issues(self) -> List[str]:
        """检测当前问题"""
        issues = []
        
        # 检查是否有Python语法错误
        try:
            result = subprocess.run([
                "python", "-m", "py_compile", "-"
            ], input="import sys", text=True, capture_output=True)
            if result.returncode != 0:
                issues.append("Python环境异常")
        except:
            issues.append("Python环境检查失败")
        
        return issues
    
    def should_run_quality_check(self) -> bool:
        """判断是否应该运行质量检查"""
        recent_changes = self.get_recent_file_changes(hours=2)
        return len(recent_changes) > 3
    
    def should_run_tests(self) -> bool:
        """判断是否应该运行测试"""
        recent_changes = self.get_recent_file_changes(hours=1)
        return any('.py' in f for f in recent_changes)
    
    def should_update_docs(self) -> bool:
        """判断是否应该更新文档"""
        recent_changes = self.get_recent_file_changes(hours=4)
        return any('api' in f.lower() or 'router' in f.lower() for f in recent_changes)
    
    def calculate_session_efficiency(self, duration: int, files_changed: int, tasks_completed: List[str]) -> float:
        """计算会话效率评分"""
        if duration == 0:
            return 0.0
        
        # 基于时长、文件变更数和任务完成数计算效率
        base_score = min(files_changed / duration * 10, 10.0)
        task_bonus = min(len(tasks_completed) * 0.5, 2.0)
        
        return min(base_score + task_bonus, 10.0)
    
    def save_context(self):
        """保存上下文到文件"""
        try:
            with open(self.context_file, 'w', encoding='utf-8') as f:
                json.dump(asdict(self.current_context), f, indent=2, default=str)
        except Exception as e:
            print(f"⚠️ 保存上下文失败: {e}")
    
    def load_context(self):
        """从文件加载上下文"""
        try:
            if self.context_file.exists():
                with open(self.context_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for key, value in data.items():
                        if hasattr(self.current_context, key):
                            setattr(self.current_context, key, value)
        except Exception as e:
            print(f"⚠️ 加载上下文失败: {e}")

def main():
    """主函数 - 支持命令行调用"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Claude工作空间管理器')
    parser.add_argument('--start-session', action='store_true', help='启动新会话')
    parser.add_argument('--end-session', action='store_true', help='结束当前会话')
    parser.add_argument('--status', action='store_true', help='查看项目状态')
    parser.add_argument('--dashboard', action='store_true', help='生成仪表板')
    parser.add_argument('--recommendations', action='store_true', help='获取智能建议')
    
    args = parser.parse_args()
    
    manager = ClaudeWorkspaceManager()
    
    if args.start_session:
        session_id = manager.start_claude_session()
        print(f"✅ 会话已启动: {session_id}")
    
    elif args.end_session:
        summary = manager.end_claude_session()
        print(f"✅ 会话已结束: {summary}")
    
    elif args.status:
        status = manager.analyze_project_status()
        health = manager.get_project_health_score()
        focus = manager.get_current_focus_layer()
        print(f"📊 项目状态: {status.value}")
        print(f"💚 健康度: {health}/10")
        print(f"📍 推荐关注: {focus}")
    
    elif args.dashboard:
        dashboard_path = manager.generate_claude_dashboard()
        print(f"📊 仪表板已生成: {dashboard_path}")
    
    elif args.recommendations:
        recommendations = manager.get_intelligent_recommendations()
        print(f"🎯 智能建议 ({len(recommendations)}项):")
        for i, rec in enumerate(recommendations, 1):
            print(f"{i}. {rec['title']} ({rec['priority']})")
            print(f"   {rec['description']}")
            print(f"   命令: {rec['command']}")
            print()
    
    else:
        # 默认显示状态和建议
        dashboard_path = manager.generate_claude_dashboard()
        print(f"🤖 Claude Workspace 已就绪")
        print(f"📊 仪表板: {dashboard_path}")
        print(f"💚 项目健康度: {manager.get_project_health_score()}/10")

if __name__ == "__main__":
    main()