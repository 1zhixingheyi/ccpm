#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Claude终端工具集
Claude Terminal Tools

专为终端版Claude设计的命令行工具集，提供快速知识管理和开发辅助功能。

主要功能:
1. 快速知识查询 - 一键搜索项目知识
2. 智能上下文提取 - 自动分析当前工作上下文
3. 开发进度跟踪 - 记录和查询开发进度
4. 代码知识关联 - 将代码变更与知识图谱关联
5. 批量知识导入 - 从文件批量导入知识
"""

import asyncio
import json
import os
import sys
import argparse
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from knowledge_management.integration.terminal_claude_optimizer import (
    get_terminal_optimizer,
    cli_store_knowledge,
    cli_search_knowledge,
    cli_batch_store
)

class ClaudeTerminalTools:
    """Claude终端工具集"""
    
    def __init__(self):
        """初始化终端工具"""
        self.optimizer = get_terminal_optimizer()
        self.context_cache = {}
        
    async def quick_search(self, query: str, limit: int = 5) -> None:
        """快速搜索知识"""
        print(f"🔍 快速搜索: '{query}'")
        print("-" * 50)
        
        results = await cli_search_knowledge(query, limit)
        
        if not results:
            print("❌ 未找到相关知识")
            return
        
        for i, result in enumerate(results, 1):
            # 处理不同格式的搜索结果
            if isinstance(result, dict):
                title = result.get('title', '未知标题')
                knowledge_type = result.get('knowledge_type', '未知')
                confidence = result.get('confidence', 0)
                content = result.get('content', '')
            else:
                # 如果result是字符串或其他格式，尝试处理
                title = f"结果 {i}"
                knowledge_type = "未知"
                confidence = 0
                content = str(result)
            
            print(f"\n{i}. {title}")
            print(f"   类型: {knowledge_type}")
            print(f"   置信度: {confidence:.2f}")
            
            if len(content) > 100:
                content = content[:100] + "..."
            print(f"   内容: {content}")
    
    async def smart_context_extract(self, file_path: str = None) -> Dict[str, Any]:
        """智能上下文提取"""
        print("🤖 正在提取智能上下文...")
        
        context = {
            "timestamp": datetime.now().isoformat(),
            "working_directory": os.getcwd(),
            "environment": "terminal_claude"
        }
        
        # 提取当前目录信息
        current_dir = Path.cwd()
        context["project_info"] = {
            "name": current_dir.name,
            "path": str(current_dir),
            "is_git_repo": (current_dir / ".git").exists()
        }
        
        # 如果指定了文件，分析文件内容
        if file_path and Path(file_path).exists():
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                context["file_analysis"] = {
                    "file_path": file_path,
                    "file_size": len(content),
                    "line_count": len(content.split('\n')),
                    "file_type": Path(file_path).suffix,
                    "modified_time": os.path.getmtime(file_path)
                }
                
                # 提取关键信息（简单版本）
                if content:
                    # 提取类和函数定义
                    classes = [line.strip() for line in content.split('\n') 
                             if line.strip().startswith('class ')]
                    functions = [line.strip() for line in content.split('\n') 
                               if line.strip().startswith('def ') or line.strip().startswith('async def ')]
                    
                    context["code_analysis"] = {
                        "classes": classes[:5],  # 前5个类
                        "functions": functions[:10]  # 前10个函数
                    }
                    
            except Exception as e:
                context["file_analysis_error"] = str(e)
        
        # 检查是否有git信息
        if context["project_info"]["is_git_repo"]:
            try:
                import subprocess
                result = subprocess.run(['git', 'branch', '--show-current'], 
                                     capture_output=True, text=True)
                if result.returncode == 0:
                    context["git_info"] = {
                        "current_branch": result.stdout.strip(),
                        "has_changes": True  # 简化版本
                    }
            except:
                pass
        
        print(f"✅ 上下文提取完成")
        print(f"   项目: {context['project_info']['name']}")
        print(f"   位置: {context['working_directory']}")
        if file_path:
            print(f"   文件: {file_path}")
        
        return context
    
    async def track_development_progress(self, milestone: str, 
                                       description: str = None,
                                       file_path: str = None) -> None:
        """跟踪开发进度"""
        print(f"📊 记录开发进度: {milestone}")
        
        # 提取当前上下文
        context = await self.smart_context_extract(file_path)
        
        # 构建进度知识
        progress_data = {
            "knowledge_id": f"progress_{int(datetime.now().timestamp())}",
            "knowledge_type": "development_progress",
            "title": f"开发进度: {milestone}",
            "content": description or f"达到里程碑: {milestone}",
            "confidence": 1.0,
            "source": "terminal_claude_progress",
            "tags": ["progress", "development", "terminal"],
            "context": context,
            "milestone": milestone,
            "created_at": datetime.now().isoformat()
        }
        
        # 存储进度知识
        success = await cli_store_knowledge(progress_data)
        
        if success:
            print(f"✅ 进度记录成功")
        else:
            print(f"❌ 进度记录失败")
    
    async def associate_code_knowledge(self, file_path: str, 
                                     knowledge_type: str,
                                     description: str) -> None:
        """关联代码与知识"""
        print(f"🔗 关联代码知识: {file_path}")
        
        if not Path(file_path).exists():
            print(f"❌ 文件不存在: {file_path}")
            return
        
        # 分析文件
        context = await self.smart_context_extract(file_path)
        
        # 构建代码知识
        code_data = {
            "knowledge_id": f"code_{hash(file_path)}_{int(datetime.now().timestamp())}",
            "knowledge_type": knowledge_type,
            "title": f"代码知识: {Path(file_path).name}",
            "content": description,
            "confidence": 0.9,
            "source": "terminal_claude_code",
            "tags": ["code", "analysis", Path(file_path).suffix.replace('.', '')],
            "context": context,
            "file_path": file_path,
            "created_at": datetime.now().isoformat()
        }
        
        # 存储代码知识
        success = await cli_store_knowledge(code_data)
        
        if success:
            print(f"✅ 代码知识关联成功")
        else:
            print(f"❌ 代码知识关联失败")
    
    async def batch_import_from_file(self, import_file: str) -> None:
        """从文件批量导入知识"""
        print(f"📦 从文件批量导入: {import_file}")
        
        if not Path(import_file).exists():
            print(f"❌ 导入文件不存在: {import_file}")
            return
        
        try:
            with open(import_file, 'r', encoding='utf-8') as f:
                if import_file.endswith('.json'):
                    data = json.load(f)
                else:
                    # 简单文本格式：每行一个知识项
                    lines = f.readlines()
                    data = []
                    for i, line in enumerate(lines):
                        if line.strip():
                            data.append({
                                "knowledge_id": f"import_{i}_{int(datetime.now().timestamp())}",
                                "knowledge_type": "imported",
                                "title": f"导入项 {i+1}",
                                "content": line.strip(),
                                "confidence": 0.7,
                                "source": "terminal_claude_import"
                            })
            
            if isinstance(data, dict):
                data = [data]
            
            # 批量存储
            stored_count = await cli_batch_store(data)
            print(f"🎉 批量导入完成: {stored_count} 项")
            
        except Exception as e:
            print(f"❌ 批量导入失败: {e}")
    
    async def show_performance_status(self) -> None:
        """显示性能状态"""
        print("📊 性能状态报告")
        print("=" * 50)
        
        try:
            report = await self.optimizer.get_terminal_performance_report()
            
            # 基础统计
            if "operation_stats" in report:
                stats = report["operation_stats"]
                print(f"总操作数: {stats.get('total_operations', 0)}")
                print(f"成功操作: {stats.get('successful_operations', 0)}")
                print(f"MCP操作: {stats.get('mcp_operations', 0)}")
                print(f"直连操作: {stats.get('direct_operations', 0)}")
                print(f"回退操作: {stats.get('fallback_operations', 0)}")
            
            # 终端优化指标
            if "terminal_claude_metrics" in report:
                metrics = report["terminal_claude_metrics"]
                print(f"\n终端优化:")
                print(f"  状态: {'✅ 启用' if metrics.get('terminal_optimizations_active') else '❌ 禁用'}")
                print(f"  缓存项: {metrics.get('cache_hit_count', 0)}")
                print(f"  直连优先: {'✅ 是' if metrics.get('direct_connection_priority') else '❌ 否'}")
                print(f"  批量大小: {metrics.get('batch_size_optimized', 'N/A')}")
            
            # 性能指标
            if "performance_metrics" in report:
                perf = report["performance_metrics"]
                print(f"\n性能指标:")
                print(f"  平均响应时间: {perf.get('average_response_time', 0):.3f}s")
                print(f"  成功率: {perf.get('success_rate', 0):.2%}")
            
        except Exception as e:
            print(f"❌ 获取性能报告失败: {e}")

# CLI命令行接口
async def main():
    """主命令行接口"""
    parser = argparse.ArgumentParser(description="Claude终端工具集")
    
    subparsers = parser.add_subparsers(dest='command', help='可用命令')
    
    # 搜索命令
    search_parser = subparsers.add_parser('search', help='快速搜索知识')
    search_parser.add_argument('query', help='搜索查询')
    search_parser.add_argument('-l', '--limit', type=int, default=5, help='结果数量限制')
    
    # 上下文命令
    context_parser = subparsers.add_parser('context', help='提取智能上下文')
    context_parser.add_argument('-f', '--file', help='分析的文件路径')
    
    # 进度命令
    progress_parser = subparsers.add_parser('progress', help='记录开发进度')
    progress_parser.add_argument('milestone', help='里程碑名称')
    progress_parser.add_argument('-d', '--description', help='进度描述')
    progress_parser.add_argument('-f', '--file', help='相关文件路径')
    
    # 关联命令
    associate_parser = subparsers.add_parser('associate', help='关联代码知识')
    associate_parser.add_argument('file_path', help='文件路径')
    associate_parser.add_argument('knowledge_type', help='知识类型')
    associate_parser.add_argument('description', help='知识描述')
    
    # 导入命令
    import_parser = subparsers.add_parser('import', help='批量导入知识')
    import_parser.add_argument('file', help='导入文件路径')
    
    # 状态命令
    subparsers.add_parser('status', help='显示性能状态')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    tools = ClaudeTerminalTools()
    
    try:
        if args.command == 'search':
            await tools.quick_search(args.query, args.limit)
        
        elif args.command == 'context':
            context = await tools.smart_context_extract(args.file)
            print("\n📋 提取的上下文:")
            print(json.dumps(context, indent=2, ensure_ascii=False))
        
        elif args.command == 'progress':
            await tools.track_development_progress(
                args.milestone, 
                args.description, 
                args.file
            )
        
        elif args.command == 'associate':
            await tools.associate_code_knowledge(
                args.file_path,
                args.knowledge_type,
                args.description
            )
        
        elif args.command == 'import':
            await tools.batch_import_from_file(args.file)
        
        elif args.command == 'status':
            await tools.show_performance_status()
        
    except KeyboardInterrupt:
        print("\n👋 操作已取消")
    except Exception as e:
        print(f"❌ 命令执行失败: {e}")

if __name__ == "__main__":
    asyncio.run(main())