#!/usr/bin/env python3
"""
Claude AI友好性优化集成启动器
一键启动所有AI友好性优化组件的集成管理器

功能:
- 统一启动所有Claude专用工具
- 集成的AI友好性优化控制台
- 自动诊断和修复系统问题
- Claude工作会话全生命周期管理
"""

import os
import sys
import json
import asyncio
import subprocess
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
import argparse

# 导入Claude专用组件
try:
    from config.claude.claude_workspace_manager import ClaudeWorkspaceManager
    from config.claude.intelligent_config_detector import IntelligentConfigDetector
    from config.claude.ai_friendly_error_handler import install_ai_error_handler
    from config.claude.claude_project_status_api import create_api_server
except ImportError as e:
    print(f"❌ 导入Claude组件失败: {e}")
    print("请确保所有AI优化组件已正确创建")
    sys.exit(1)

class ClaudeAIOptimizer:
    """Claude AI友好性优化集成管理器"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.workspace_manager = None
        self.config_detector = None
        self.error_handler = None
        self.api_server = None
        
        # 运行状态
        self.components_status = {
            "workspace_manager": False,
            "config_detector": False,
            "error_handler": False,
            "api_server": False
        }
        
        self.api_server_process = None
    
    def initialize_components(self):
        """初始化所有AI优化组件"""
        print("🚀 初始化Claude AI友好性优化组件...")
        
        try:
            # 初始化工作空间管理器
            print("📋 初始化工作空间管理器...")
            self.workspace_manager = ClaudeWorkspaceManager()
            self.components_status["workspace_manager"] = True
            print("✅ 工作空间管理器初始化成功")
            
            # 初始化配置检测器
            print("🔍 初始化智能配置检测器...")
            self.config_detector = IntelligentConfigDetector()
            self.components_status["config_detector"] = True
            print("✅ 智能配置检测器初始化成功")
            
            # 初始化错误处理器
            print("🛠️ 初始化AI友好错误处理器...")
            self.error_handler = install_ai_error_handler()
            self.components_status["error_handler"] = True
            print("✅ AI友好错误处理器初始化成功")
            
            # 初始化API服务器
            print("🌐 初始化项目状态API服务器...")
            self.api_server = create_api_server()
            self.components_status["api_server"] = True
            print("✅ 项目状态API服务器初始化成功")
            
            print("🎉 所有Claude AI优化组件初始化完成!")
            return True
            
        except Exception as e:
            print(f"❌ 组件初始化失败: {e}")
            return False
    
    def run_comprehensive_diagnosis(self):
        """运行综合诊断"""
        print("\n🔍 运行Claude AI优化系统综合诊断...")
        
        diagnosis_results = {
            "project_status": None,
            "config_issues": None,
            "recommendations": None,
            "health_score": None
        }
        
        try:
            # 项目状态分析
            print("📊 分析项目状态...")
            if self.workspace_manager:
                status = self.workspace_manager.analyze_project_status()
                health_score = self.workspace_manager.get_project_health_score()
                diagnosis_results["project_status"] = status.value
                diagnosis_results["health_score"] = health_score
                print(f"  项目状态: {status.value}")
                print(f"  健康度: {health_score}/10")
            
            # 配置问题检测
            print("⚙️ 检测配置问题...")
            if self.config_detector:
                issues = self.config_detector.detect_all_issues()
                diagnosis_results["config_issues"] = len(issues)
                auto_fixable = sum(1 for issue in issues if issue.auto_fixable)
                print(f"  发现问题: {len(issues)} 个 (可自动修复: {auto_fixable})")
            
            # 生成智能建议
            print("💡 生成智能建议...")
            if self.workspace_manager:
                recommendations = self.workspace_manager.get_intelligent_recommendations()
                diagnosis_results["recommendations"] = len(recommendations)
                print(f"  智能建议: {len(recommendations)} 条")
            
            return diagnosis_results
            
        except Exception as e:
            print(f"❌ 诊断过程异常: {e}")
            return diagnosis_results
    
    def auto_optimize(self):
        """自动优化系统"""
        print("\n🔧 开始自动优化系统...")
        
        optimization_results = []
        
        try:
            # 自动修复配置问题
            if self.config_detector:
                print("⚙️ 自动修复配置问题...")
                issues = self.config_detector.detect_all_issues()
                if issues:
                    fix_results = self.config_detector.auto_fix_issues(auto_fix_all=True)
                    success_count = sum(1 for success in fix_results.values() if success)
                    optimization_results.append(f"配置修复: {success_count}/{len(fix_results)} 个问题已修复")
                    print(f"✅ 配置修复完成: {success_count}/{len(fix_results)}")
                else:
                    optimization_results.append("配置检查: 无需修复")
                    print("✅ 配置状态良好，无需修复")
            
            # 更新项目仪表板
            if self.workspace_manager:
                print("📊 更新项目仪表板...")
                dashboard_path = self.workspace_manager.generate_claude_dashboard()
                optimization_results.append(f"仪表板已更新: {dashboard_path}")
                print(f"✅ 仪表板已更新")
            
            print("🎉 自动优化完成!")
            return optimization_results
            
        except Exception as e:
            print(f"❌ 自动优化异常: {e}")
            return optimization_results
    
    def start_claude_session(self, session_type: str = "development"):
        """启动Claude工作会话"""
        print(f"\n🤖 启动Claude工作会话 (类型: {session_type})")
        
        if not self.workspace_manager:
            print("❌ 工作空间管理器未初始化")
            return None
        
        try:
            session_id = self.workspace_manager.start_claude_session(session_type)
            print(f"✅ 会话启动成功: {session_id}")
            
            # 显示当前推荐关注的层级
            focus_layer = self.workspace_manager.get_current_focus_layer()
            print(f"📍 推荐关注层级: {focus_layer}")
            
            # 显示智能建议
            recommendations = self.workspace_manager.get_intelligent_recommendations()
            if recommendations:
                print(f"💡 当前有 {len(recommendations)} 条智能建议:")
                for i, rec in enumerate(recommendations[:3], 1):  # 显示前3条
                    print(f"  {i}. {rec['title']} ({rec['priority']})")
            
            return session_id
            
        except Exception as e:
            print(f"❌ 启动会话失败: {e}")
            return None
    
    def end_claude_session(self):
        """结束Claude工作会话"""
        print("\n⏹️ 结束Claude工作会话...")
        
        if not self.workspace_manager:
            print("❌ 工作空间管理器未初始化")
            return None
        
        try:
            session_summary = self.workspace_manager.end_claude_session()
            print(f"✅ 会话已结束")
            print(f"📊 会话总结: {session_summary.get('summary', '无可用总结')}")
            
            return session_summary
            
        except Exception as e:
            if "没有活跃的会话" in str(e):
                print("ℹ️ 当前没有活跃的工作会话")
            else:
                print(f"❌ 结束会话失败: {e}")
            return None
    
    def start_api_server_async(self, host: str = "127.0.0.1", port: int = 8080):
        """异步启动API服务器"""
        if not self.api_server:
            print("❌ API服务器未初始化")
            return False
        
        def run_server():
            try:
                self.api_server.run(host=host, port=port, debug=False)
            except Exception as e:
                print(f"❌ API服务器启动失败: {e}")
        
        # 在后台线程中启动服务器
        server_thread = threading.Thread(target=run_server, daemon=True)
        server_thread.start()
        
        # 等待服务器启动
        time.sleep(2)
        print(f"🌐 API服务器已启动: http://{host}:{port}")
        print(f"📊 项目仪表板: http://{host}:{port}/")
        print(f"📚 API文档: http://{host}:{port}/docs")
        
        return True
    
    def display_status_summary(self):
        """显示状态总结"""
        print("\n" + "="*60)
        print("📊 Claude AI优化系统状态总结")
        print("="*60)
        
        # 组件状态
        print("🔧 组件状态:")
        for component, status in self.components_status.items():
            status_icon = "✅" if status else "❌"
            component_name = {
                "workspace_manager": "工作空间管理器",
                "config_detector": "智能配置检测器", 
                "error_handler": "AI友好错误处理器",
                "api_server": "项目状态API服务器"
            }.get(component, component)
            print(f"  {status_icon} {component_name}")
        
        # 项目健康度
        if self.workspace_manager:
            try:
                health_score = self.workspace_manager.get_project_health_score()
                health_icon = "💚" if health_score >= 7 else "💛" if health_score >= 5 else "❤️"
                print(f"\n{health_icon} 项目健康度: {health_score}/10")
                
                # 推荐关注层级
                focus_layer = self.workspace_manager.get_current_focus_layer()
                print(f"📍 推荐关注: {focus_layer}")
                
            except Exception as e:
                print(f"⚠️ 获取项目状态失败: {e}")
        
        print("="*60)
    
    def interactive_mode(self):
        """交互模式"""
        print("\n🎮 Claude AI优化系统 - 交互模式")
        print("输入数字选择操作，或输入 'help' 查看帮助")
        
        while True:
            try:
                print("\n可用操作:")
                print("1. 运行综合诊断")
                print("2. 自动优化系统")  
                print("3. 启动Claude会话")
                print("4. 结束Claude会话")
                print("5. 启动API服务器")
                print("6. 显示状态总结")
                print("7. 退出")
                
                choice = input("\n请选择操作 (1-7): ").strip()
                
                if choice == "1":
                    self.run_comprehensive_diagnosis()
                elif choice == "2":
                    self.auto_optimize()
                elif choice == "3":
                    session_type = input("会话类型 (development/testing/debugging) [development]: ").strip() or "development"
                    self.start_claude_session(session_type)
                elif choice == "4":
                    self.end_claude_session()
                elif choice == "5":
                    host = input("API主机 (127.0.0.1): ").strip() or "127.0.0.1"
                    port = input("API端口 (8080): ").strip() or "8080"
                    self.start_api_server_async(host, int(port))
                elif choice == "6":
                    self.display_status_summary()
                elif choice == "7":
                    print("👋 退出Claude AI优化系统")
                    break
                elif choice.lower() == "help":
                    print("\n📚 帮助信息:")
                    print("- 综合诊断: 检查项目状态和配置问题")
                    print("- 自动优化: 自动修复可修复的问题")
                    print("- Claude会话: 管理AI工作会话")
                    print("- API服务器: 启动Web界面和API接口")
                    print("- 状态总结: 查看系统整体状态")
                else:
                    print("❌ 无效选择，请输入 1-7 或 'help'")
                    
            except KeyboardInterrupt:
                print("\n\n👋 用户中断，退出系统")
                break
            except Exception as e:
                print(f"❌ 操作异常: {e}")

def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="Claude AI友好性优化集成系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  python claude_ai_optimizer.py --init                    # 初始化所有组件
  python claude_ai_optimizer.py --diagnose                # 运行诊断
  python claude_ai_optimizer.py --optimize                # 自动优化
  python claude_ai_optimizer.py --start-session          # 启动Claude会话
  python claude_ai_optimizer.py --api-server             # 启动API服务器
  python claude_ai_optimizer.py --interactive            # 交互模式
        """
    )
    
    parser.add_argument('--init', action='store_true', help='初始化所有AI优化组件')
    parser.add_argument('--diagnose', action='store_true', help='运行综合诊断')
    parser.add_argument('--optimize', action='store_true', help='自动优化系统')
    parser.add_argument('--start-session', metavar='TYPE', nargs='?', const='development', help='启动Claude会话')
    parser.add_argument('--end-session', action='store_true', help='结束Claude会话')
    parser.add_argument('--api-server', action='store_true', help='启动API服务器')
    parser.add_argument('--host', default='127.0.0.1', help='API服务器主机')
    parser.add_argument('--port', type=int, default=8080, help='API服务器端口')
    parser.add_argument('--interactive', action='store_true', help='启动交互模式')
    parser.add_argument('--status', action='store_true', help='显示状态总结')
    
    args = parser.parse_args()
    
    # 创建AI优化器实例
    optimizer = ClaudeAIOptimizer()
    
    # 如果没有参数，默认显示帮助
    if not any(vars(args).values()):
        parser.print_help()
        return
    
    # 初始化组件
    if not optimizer.initialize_components():
        print("❌ 组件初始化失败，退出")
        return 1
    
    try:
        # 执行相应操作
        if args.init:
            print("✅ 所有AI优化组件已初始化")
            
        if args.diagnose:
            optimizer.run_comprehensive_diagnosis()
            
        if args.optimize:
            optimizer.auto_optimize()
            
        if args.start_session:
            optimizer.start_claude_session(args.start_session)
            
        if args.end_session:
            optimizer.end_claude_session()
            
        if args.api_server:
            optimizer.start_api_server_async(args.host, args.port)
            print("按 Ctrl+C 停止API服务器")
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                print("\n🛑 API服务器已停止")
            
        if args.status:
            optimizer.display_status_summary()
            
        if args.interactive:
            optimizer.interactive_mode()
            
    except KeyboardInterrupt:
        print("\n\n👋 用户中断，退出系统")
        return 0
    except Exception as e:
        print(f"❌ 系统异常: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())