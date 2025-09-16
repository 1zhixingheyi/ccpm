#!/usr/bin/env python3
"""
claude_workspace智能查询脚本
为Claude AI提供高效的信息查找和上下文获取功能

使用方法:
    python claude_workspace_query.py --search "风险管理模块"
    python claude_workspace_query.py --object "Redis" --dimension "需要做什么"
    python claude_workspace_query.py --status "开发中" --priority "P0"
    python claude_workspace_query.py --summary
"""

import os
import re
import json
import argparse
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import hashlib

class ClaudeWorkspaceQuery:
    """claude_workspace智能查询器"""
    
    def __init__(self, workspace_path: str = None):
        self.workspace_path = Path(workspace_path) if workspace_path else Path("E:/AI/code_2/lianghua/lianghuakaifa_v2/claude_workspace")
        
        # 核心文档映射
        self.core_documents = {
            "CLAUDE_MAIN.md": "主控台，当前状态和核心对象信息",
            "PROJECT_TREE.md": "项目结构树和模块级任务管理",
            "WORKFLOW_GUIDE.md": "技术实现方法库",
            "QUICK_INDEX.md": "快速索引和导航指南",
            "EFFICIENCY_OPTIMIZATION_GUIDE.md": "使用效率优化指南"
        }
        
        # 状态标识符映射
        self.status_patterns = {
            "已完成": ["✅ 已完成", "✅", "已完成"],
            "开发中": ["🔄 开发中", "🔄", "开发中"],
            "计划中": ["📝 计划中", "📝", "计划中"],
            "需重构": ["⚠️ 需重构", "⚠️", "需重构"],
            "配置项": ["🔧 配置项", "🔧", "配置项"]
        }
        
        # 优先级模式
        self.priority_patterns = {
            "P0": ["P0_关键", "P0关键", "P0级", "P0"],
            "P1": ["P1_重要", "P1重要", "P1级", "P1"],
            "P2": ["P2_一般", "P2一般", "P2级", "P2"],
            "P3": ["P3_可选", "P3可选", "P3级", "P3"]
        }
        
        # 四维信息模式
        self.dimension_patterns = {
            "做过什么": ["✅ 做过什么", "做过什么", "已完成工作"],
            "错过什么": ["⚠️ 错过什么", "错过什么", "遇到问题"],
            "需要做什么": ["🎯 需要做什么", "需要做什么", "待办任务"],
            "怎么做": ["🚀 怎么做", "怎么做", "实施方法"]
        }

    def search_by_keyword(self, keyword: str, file_pattern: str = "*.md") -> List[Dict]:
        """按关键词搜索"""
        results = []
        
        for md_file in self.workspace_path.rglob(file_pattern):
            if md_file.is_file():
                try:
                    with open(md_file, 'r', encoding='utf-8') as f:
                        content = f.read()
                        lines = content.split('\n')
                        
                    # 查找包含关键词的行
                    for line_no, line in enumerate(lines, 1):
                        if keyword.lower() in line.lower():
                            context = self._get_context(lines, line_no, context_lines=2)
                            results.append({
                                "file": str(md_file.relative_to(self.workspace_path)),
                                "line_number": line_no,
                                "matched_line": line.strip(),
                                "context": context,
                                "relevance_score": self._calculate_relevance(line, keyword)
                            })
                            
                except Exception as e:
                    continue
        
        # 按相关性分数排序
        results.sort(key=lambda x: x["relevance_score"], reverse=True)
        return results[:10]  # 返回前10个最相关的结果

    def search_by_object(self, object_name: str, dimension: str = None) -> Dict:
        """按对象名称搜索四维信息"""
        # 在CLAUDE_MAIN.md中查找对象
        main_file = self.workspace_path / "CLAUDE_MAIN.md"
        
        if not main_file.exists():
            return {"error": "CLAUDE_MAIN.md not found"}
        
        try:
            with open(main_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 查找对象部分
            object_pattern = rf"### 🔥 {re.escape(object_name)}|### 🌐 {re.escape(object_name)}|### 🔷 {re.escape(object_name)}"
            match = re.search(object_pattern, content, re.IGNORECASE)
            
            if not match:
                return {"error": f"Object '{object_name}' not found"}
            
            # 提取对象信息
            start_pos = match.start()
            # 查找下一个对象的开始位置
            next_object = re.search(r'\n### 🔥|### 🌐|### 🔷', content[start_pos + 1:])
            end_pos = start_pos + 1 + next_object.start() if next_object else len(content)
            
            object_content = content[start_pos:end_pos]
            
            # 解析四维信息
            dimensions = {}
            for dim_key, patterns in self.dimension_patterns.items():
                for pattern in patterns:
                    if pattern in object_content:
                        # 提取该维度的内容
                        dim_content = self._extract_dimension_content(object_content, pattern)
                        dimensions[dim_key] = dim_content
                        break
            
            result = {
                "object_name": object_name,
                "file": "CLAUDE_MAIN.md",
                "full_content": object_content,
                "dimensions": dimensions
            }
            
            # 如果指定了特定维度，只返回该维度
            if dimension and dimension in dimensions:
                result["focused_dimension"] = {dimension: dimensions[dimension]}
            
            return result
            
        except Exception as e:
            return {"error": f"Error reading CLAUDE_MAIN.md: {str(e)}"}

    def search_by_status(self, status: str, priority: str = None) -> List[Dict]:
        """按状态搜索，可选指定优先级"""
        results = []
        
        # 获取状态模式
        status_patterns = self.status_patterns.get(status, [status])
        priority_patterns = self.priority_patterns.get(priority, []) if priority else []
        
        for md_file in self.workspace_path.rglob("*.md"):
            if md_file.is_file():
                try:
                    with open(md_file, 'r', encoding='utf-8') as f:
                        content = f.read()
                        lines = content.split('\n')
                    
                    for line_no, line in enumerate(lines, 1):
                        # 检查状态匹配
                        status_match = any(pattern in line for pattern in status_patterns)
                        
                        if status_match:
                            # 检查优先级匹配 (如果指定)
                            priority_match = True
                            if priority_patterns:
                                priority_match = any(pattern in line for pattern in priority_patterns)
                            
                            if priority_match:
                                context = self._get_context(lines, line_no, context_lines=3)
                                results.append({
                                    "file": str(md_file.relative_to(self.workspace_path)),
                                    "line_number": line_no,
                                    "matched_line": line.strip(),
                                    "context": context,
                                    "status": status,
                                    "priority": priority if priority else "未指定"
                                })
                                
                except Exception as e:
                    continue
        
        return results

    def get_workspace_summary(self) -> Dict:
        """获取claude_workspace系统概览"""
        summary = {
            "generation_time": datetime.now().isoformat(),
            "workspace_path": str(self.workspace_path),
            "core_documents": {},
            "file_statistics": {},
            "recent_changes": []
        }
        
        # 统计核心文档
        for doc_name, description in self.core_documents.items():
            doc_path = self.workspace_path / doc_name
            if doc_path.exists():
                stat = doc_path.stat()
                summary["core_documents"][doc_name] = {
                    "exists": True,
                    "description": description,
                    "size_kb": round(stat.st_size / 1024, 2),
                    "modified": datetime.fromtimestamp(stat.st_mtime).isoformat()
                }
            else:
                summary["core_documents"][doc_name] = {
                    "exists": False,
                    "description": description
                }
        
        # 统计所有markdown文件
        md_files = list(self.workspace_path.rglob("*.md"))
        summary["file_statistics"] = {
            "total_md_files": len(md_files),
            "total_size_kb": round(sum(f.stat().st_size for f in md_files if f.is_file()) / 1024, 2),
            "directories": len(list(self.workspace_path.rglob("*/")))
        }
        
        # 获取最近修改的文件
        recent_files = sorted(
            [(f, f.stat().st_mtime) for f in md_files if f.is_file()],
            key=lambda x: x[1], reverse=True
        )[:5]
        
        summary["recent_changes"] = [
            {
                "file": str(f.relative_to(self.workspace_path)),
                "modified": datetime.fromtimestamp(mtime).isoformat()
            }
            for f, mtime in recent_files
        ]
        
        return summary

    def _get_context(self, lines: List[str], target_line: int, context_lines: int = 2) -> str:
        """获取指定行的上下文"""
        start = max(0, target_line - context_lines - 1)
        end = min(len(lines), target_line + context_lines)
        
        context_lines_list = []
        for i in range(start, end):
            prefix = ">>> " if i == target_line - 1 else "    "
            context_lines_list.append(f"{prefix}{lines[i]}")
        
        return "\n".join(context_lines_list)

    def _calculate_relevance(self, line: str, keyword: str) -> float:
        """计算相关性分数"""
        line_lower = line.lower()
        keyword_lower = keyword.lower()
        
        score = 0.0
        
        # 完全匹配
        if keyword_lower == line_lower.strip():
            score += 10.0
        
        # 标题中匹配
        if line.startswith('#') and keyword_lower in line_lower:
            score += 5.0
        
        # 重要标识符附近匹配
        important_markers = ['✅', '🔄', '📝', '⚠️', 'P0', 'P1']
        if any(marker in line for marker in important_markers) and keyword_lower in line_lower:
            score += 3.0
        
        # 普通匹配
        if keyword_lower in line_lower:
            score += 1.0
        
        # 长度惩罚 (较短的匹配行更相关)
        score *= max(0.1, 1.0 - len(line) / 200)
        
        return score

    def _extract_dimension_content(self, object_content: str, dimension_pattern: str) -> str:
        """提取四维信息的具体内容"""
        # 查找维度开始位置
        start_match = re.search(re.escape(dimension_pattern), object_content)
        if not start_match:
            return ""
        
        start_pos = start_match.end()
        
        # 查找下一个维度的开始位置
        next_dimension_patterns = [
            r'\*\*✅ 做过什么\*\*',
            r'\*\*⚠️ 错过什么\*\*', 
            r'\*\*🎯 需要做什么\*\*',
            r'\*\*🚀 怎么做\*\*'
        ]
        
        next_positions = []
        for pattern in next_dimension_patterns:
            match = re.search(pattern, object_content[start_pos:])
            if match:
                next_positions.append(start_pos + match.start())
        
        # 找到最近的下一个维度位置
        end_pos = min(next_positions) if next_positions else len(object_content)
        
        dimension_content = object_content[start_pos:end_pos].strip()
        
        # 清理内容，移除多余的标记
        dimension_content = re.sub(r'^:\s*', '', dimension_content)
        dimension_content = re.sub(r'\n\*\*.*?\*\*.*?$', '', dimension_content, flags=re.MULTILINE)
        
        return dimension_content

def main():
    parser = argparse.ArgumentParser(description='claude_workspace智能查询工具')
    parser.add_argument('--search', type=str, help='按关键词搜索')
    parser.add_argument('--object', type=str, help='按对象名称查询')
    parser.add_argument('--dimension', type=str, choices=['做过什么', '错过什么', '需要做什么', '怎么做'], help='指定查询的四维信息')
    parser.add_argument('--status', type=str, choices=['已完成', '开发中', '计划中', '需重构', '配置项'], help='按状态搜索')
    parser.add_argument('--priority', type=str, choices=['P0', 'P1', 'P2', 'P3'], help='指定优先级过滤')
    parser.add_argument('--summary', action='store_true', help='获取工作区概览')
    parser.add_argument('--workspace-path', type=str, help='指定claude_workspace路径')
    
    args = parser.parse_args()
    
    # 创建查询器
    query_tool = ClaudeWorkspaceQuery(args.workspace_path)
    
    # 执行查询
    if args.summary:
        result = query_tool.get_workspace_summary()
        print("# 📊 claude_workspace 系统概览")
        print(f"**生成时间**: {result['generation_time']}")
        print(f"**工作区路径**: {result['workspace_path']}")
        print()
        
        print("## 📋 核心文档状态")
        for doc_name, info in result['core_documents'].items():
            status = "✅" if info['exists'] else "❌"
            print(f"- {status} **{doc_name}**: {info['description']}")
            if info['exists']:
                print(f"  - 大小: {info['size_kb']} KB")
                print(f"  - 修改时间: {info['modified']}")
        print()
        
        print("## 📊 文件统计")
        stats = result['file_statistics']
        print(f"- 总文档数: {stats['total_md_files']} 个")
        print(f"- 总大小: {stats['total_size_kb']} KB")
        print(f"- 目录数: {stats['directories']} 个")
        print()
        
        print("## 🕐 最近变更")
        for change in result['recent_changes']:
            print(f"- **{change['file']}**: {change['modified']}")
        
    elif args.search:
        results = query_tool.search_by_keyword(args.search)
        print(f"# 🔍 搜索结果: '{args.search}'")
        print(f"找到 {len(results)} 个相关结果")
        print()
        
        for i, result in enumerate(results, 1):
            print(f"## {i}. {result['file']}:{result['line_number']}")
            print(f"**相关性**: {result['relevance_score']:.2f}")
            print("**匹配内容**:")
            print("```")
            print(result['context'])
            print("```")
            print()
        
    elif args.object:
        result = query_tool.search_by_object(args.object, args.dimension)
        if 'error' in result:
            print(f"❌ 错误: {result['error']}")
        else:
            print(f"# 🔷 对象信息: {result['object_name']}")
            print(f"**来源文件**: {result['file']}")
            print()
            
            if args.dimension and 'focused_dimension' in result:
                dim_name, dim_content = list(result['focused_dimension'].items())[0]
                print(f"## {dim_name}")
                print(dim_content)
            else:
                print("## 📋 四维信息概览")
                for dim_name, dim_content in result['dimensions'].items():
                    print(f"### {dim_name}")
                    print(dim_content[:200] + "..." if len(dim_content) > 200 else dim_content)
                    print()
        
    elif args.status:
        results = query_tool.search_by_status(args.status, args.priority)
        priority_text = f" (优先级: {args.priority})" if args.priority else ""
        print(f"# 📋 状态搜索: {args.status}{priority_text}")
        print(f"找到 {len(results)} 个匹配项")
        print()
        
        for i, result in enumerate(results, 1):
            print(f"## {i}. {result['file']}:{result['line_number']}")
            print(f"**状态**: {result['status']} | **优先级**: {result['priority']}")
            print("**内容**:")
            print("```")
            print(result['context'])
            print("```")
            print()
        
    else:
        print("❌ 请指定查询参数。使用 --help 查看用法。")

if __name__ == "__main__":
    main()