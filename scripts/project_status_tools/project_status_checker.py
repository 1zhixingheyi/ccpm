#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
项目状态检查工具集成入口
Author: 多专家决策系统
Created: 2025-09-04
Version: 1.0.0

Description:
    统一的项目状态检查工具入口，根据需求自动选择合适的检查级别，
    实现三级工作流的智能调度和结果整合。
"""

import os
import sys
import json
import subprocess
import argparse
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# 确保在正确的目录下执行
SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent.parent

class ProjectStatusChecker:
    """项目状态检查工具集成器"""
    
    def __init__(self):
        self.script_dir = SCRIPT_DIR
        self.project_root = PROJECT_ROOT
        self.results = {
            "check_timestamp": datetime.now().isoformat(),
            "level": None,
            "tools_executed": [],
            "summary": {},
            "recommendations": []
        }
    
    def execute_tool(self, tool_name: str, args: List[str]) -> Tuple[int, str, str]:
        """执行指定的工具"""
        tool_path = self.script_dir / tool_name
        
        if not tool_path.exists():
            return 1, "", f"工具不存在: {tool_path}"
        
        # 切换到项目根目录执行
        original_cwd = os.getcwd()
        try:
            os.chdir(self.project_root)
            
            if tool_name.endswith('.py'):
                cmd = [sys.executable, str(tool_path)] + args
            elif tool_name.endswith('.sh'):
                cmd = ['bash', str(tool_path)] + args
            else:
                return 1, "", f"不支持的工具类型: {tool_name}"
            
            result = subprocess.run(
                cmd, 
                capture_output=True, 
                text=True, 
                encoding='utf-8'
            )
            
            return result.returncode, result.stdout, result.stderr
            
        finally:
            os.chdir(original_cwd)
    
    def level_1_check(self, layer: Optional[str] = None, 
                     check_similar: Optional[str] = None) -> Dict:
        """Level 1 快速检查 (2-5分钟)"""
        print("🚀 执行 Level 1 快速检查...")
        
        results = {
            "level": 1,
            "duration_minutes": "2-5",
            "tools": {},
            "issues": [],
            "recommendations": []
        }
        
        # 1. 项目状态检查
        if layer:
            print(f"  检查层级: {layer}")
            code, stdout, stderr = self.execute_tool(
                "check_project_status.py", 
                ["--layer", layer]
            )
        else:
            print("  检查所有层级...")
            code, stdout, stderr = self.execute_tool(
                "check_project_status.py", []
            )
        
        results["tools"]["project_status"] = {
            "exit_code": code,
            "output": stdout[:500] + "..." if len(stdout) > 500 else stdout,
            "error": stderr
        }
        
        if code != 0:
            results["issues"].append(f"项目状态检查失败: {stderr}")
        
        # 2. 同类问题检查（如果指定了关键词）
        if check_similar:
            print(f"  检查同类问题: {check_similar}")
            code, stdout, stderr = self.execute_tool(
                "check_similar_issues.sh", []
            )
            
            # 过滤结果
            if check_similar in stdout:
                filtered_output = "\n".join([
                    line for line in stdout.split("\n") 
                    if check_similar.lower() in line.lower()
                ][:10])
                results["tools"]["similar_issues"] = {
                    "exit_code": code,
                    "output": filtered_output,
                    "filter": check_similar
                }
        
        # 生成建议
        if results["issues"]:
            results["recommendations"].append("修复发现的问题后重新检查")
        else:
            results["recommendations"].append("状态正常，可以继续开发")
        
        return results
    
    def level_2_check(self) -> Dict:
        """Level 2 完整性检查 (10-20分钟)"""
        print("🔍 执行 Level 2 完整性检查...")
        
        results = {
            "level": 2,
            "duration_minutes": "10-20",
            "tools": {},
            "issues": [],
            "recommendations": []
        }
        
        tools_to_run = [
            ("check_project_status.py", []),
            ("check_doc_sync.py", []),
            ("check_similar_issues.sh", [])
        ]
        
        for tool_name, args in tools_to_run:
            print(f"  运行 {tool_name}...")
            code, stdout, stderr = self.execute_tool(tool_name, args)
            
            tool_key = tool_name.replace('.py', '').replace('.sh', '')
            results["tools"][tool_key] = {
                "exit_code": code,
                "output": stdout[:1000] + "..." if len(stdout) > 1000 else stdout,
                "error": stderr
            }
            
            if code != 0:
                results["issues"].append(f"{tool_name} 执行失败: {stderr}")
        
        # 分析结果并生成建议
        self._analyze_level_2_results(results)
        
        return results
    
    def level_3_check(self, expert_review: bool = False) -> Dict:
        """Level 3 深度完整性检查 (30-60分钟)"""
        print("🎯 执行 Level 3 深度完整性检查...")
        
        results = {
            "level": 3,
            "duration_minutes": "30-60",
            "tools": {},
            "issues": [],
            "recommendations": [],
            "expert_review_required": expert_review
        }
        
        # 执行所有工具并生成详细报告
        tools_with_json = [
            ("check_project_status.py", ["--format", "json"]),
            ("check_doc_sync.py", ["--format", "json"]),
            ("check_similar_issues.sh", [])
        ]
        
        for tool_name, args in tools_with_json:
            print(f"  运行 {tool_name} (详细模式)...")
            code, stdout, stderr = self.execute_tool(tool_name, args)
            
            tool_key = tool_name.replace('.py', '').replace('.sh', '')
            results["tools"][tool_key] = {
                "exit_code": code,
                "output": stdout,
                "error": stderr
            }
            
            if code != 0:
                results["issues"].append(f"{tool_name} 执行失败: {stderr}")
            
            # 尝试解析JSON结果
            if tool_name.endswith('.py') and code == 0:
                try:
                    json_result = json.loads(stdout)
                    results["tools"][tool_key]["parsed_data"] = json_result
                except json.JSONDecodeError:
                    pass
        
        # 生成深度分析
        self._analyze_level_3_results(results)
        
        if expert_review:
            results["recommendations"].append("🎯 建议启动多专家审核流程")
            results["recommendations"].append("📋 准备专家审核材料: 架构文档、测试报告、性能基准")
        
        return results
    
    def _analyze_level_2_results(self, results: Dict):
        """分析Level 2结果"""
        # 检查文档同步问题
        doc_sync = results["tools"].get("check_doc_sync", {})
        if "不一致" in doc_sync.get("output", ""):
            results["issues"].append("发现文档状态与实际代码不同步")
            results["recommendations"].append("更新不一致的文档状态描述")
        
        # 检查同类问题
        similar_issues = results["tools"].get("check_similar_issues", {})
        if "WARNING" in similar_issues.get("output", ""):
            results["issues"].append("发现潜在的同类问题")
            results["recommendations"].append("处理发现的同类配置或状态问题")
        
        if not results["issues"]:
            results["recommendations"].append("✅ 项目状态良好，文档同步正常")
        
    def _analyze_level_3_results(self, results: Dict):
        """分析Level 3结果"""
        total_issues = 0
        
        # 统计各工具发现的问题
        for tool_name, tool_result in results["tools"].items():
            if tool_result["exit_code"] != 0:
                total_issues += 1
            
            # 分析JSON数据
            parsed_data = tool_result.get("parsed_data")
            if parsed_data:
                if "issues_found" in parsed_data:
                    total_issues += parsed_data["issues_found"]
                
                if "summary" in parsed_data:
                    summary = parsed_data["summary"]
                    if isinstance(summary, dict) and summary.get("status") == "需要修复":
                        total_issues += 1
        
        results["summary"]["total_issues_found"] = total_issues
        results["summary"]["overall_status"] = "健康" if total_issues == 0 else f"发现{total_issues}个问题"
        
        # 生成具体建议
        if total_issues == 0:
            results["recommendations"].extend([
                "🎉 项目状态优秀，所有检查通过",
                "📋 可以考虑发布或进入下一开发阶段",
                "🔄 建议建立定期检查机制"
            ])
        elif total_issues <= 3:
            results["recommendations"].extend([
                f"⚠️ 发现{total_issues}个问题，建议优先修复",
                "📋 问题修复后重新运行Level 2检查",
                "🎯 考虑启动相关专家审核"
            ])
        else:
            results["recommendations"].extend([
                f"🚨 发现{total_issues}个问题，需要系统性修复",
                "📋 建议分优先级逐步修复问题",
                "🎯 强烈建议启动多专家审核流程",
                "⏸️ 暂缓发布，专注问题修复"
            ])
    
    def save_results(self, results: Dict, output_dir: Optional[str] = None):
        """保存检查结果"""
        if output_dir:
            output_path = Path(output_dir)
            output_path.mkdir(parents=True, exist_ok=True)
        else:
            output_path = self.project_root / "reports"
            output_path.mkdir(exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        level = results.get("level", "unknown")
        
        # 保存JSON格式
        json_file = output_path / f"project_status_L{level}_{timestamp}.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        # 保存Markdown格式报告
        md_file = output_path / f"project_status_L{level}_{timestamp}.md"
        with open(md_file, 'w', encoding='utf-8') as f:
            f.write(self._generate_markdown_report(results))
        
        print(f"📁 结果已保存:")
        print(f"  JSON: {json_file}")
        print(f"  Markdown: {md_file}")
    
    def _generate_markdown_report(self, results: Dict) -> str:
        """生成Markdown格式报告"""
        level = results.get("level", "Unknown")
        timestamp = results.get("check_timestamp", datetime.now().isoformat())
        
        report = [
            f"# 项目状态检查报告 - Level {level}",
            f"",
            f"**检查时间**: {timestamp}",
            f"**检查级别**: Level {level}",
            f"**预估时长**: {results.get('duration_minutes', 'Unknown')} 分钟",
            f"",
            f"## 📊 执行摘要",
            f""
        ]
        
        # 工具执行结果
        tools = results.get("tools", {})
        if tools:
            report.append("### 🛠️ 工具执行状态")
            report.append("")
            report.append("| 工具 | 状态 | 说明 |")
            report.append("|------|------|------|")
            
            for tool_name, tool_result in tools.items():
                status = "✅ 成功" if tool_result["exit_code"] == 0 else "❌ 失败"
                error = tool_result.get("error", "").strip()
                description = error[:50] + "..." if len(error) > 50 else error or "正常执行"
                report.append(f"| {tool_name} | {status} | {description} |")
            
            report.append("")
        
        # 发现的问题
        issues = results.get("issues", [])
        if issues:
            report.append("### ⚠️ 发现的问题")
            report.append("")
            for i, issue in enumerate(issues, 1):
                report.append(f"{i}. {issue}")
            report.append("")
        
        # 建议
        recommendations = results.get("recommendations", [])
        if recommendations:
            report.append("### 🎯 建议操作")
            report.append("")
            for i, rec in enumerate(recommendations, 1):
                report.append(f"{i}. {rec}")
            report.append("")
        
        # 详细结果
        report.append("### 📋 详细结果")
        report.append("")
        for tool_name, tool_result in tools.items():
            report.append(f"#### {tool_name}")
            report.append("```")
            output = tool_result.get("output", "")[:2000]  # 限制长度
            if len(tool_result.get("output", "")) > 2000:
                output += "\n... (输出太长，已截断)"
            report.append(output)
            report.append("```")
            report.append("")
        
        return "\n".join(report)

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="项目状态检查工具集成入口")
    
    parser.add_argument("--level", "-l", type=int, choices=[1, 2, 3], 
                       help="检查级别: 1=快速检查, 2=完整性检查, 3=深度检查")
    parser.add_argument("--layer", help="指定检查的层级 (仅Level 1)")
    parser.add_argument("--check-similar", help="检查同类问题的关键词 (仅Level 1)")
    parser.add_argument("--expert-review", action="store_true", 
                       help="启动多专家审核准备 (仅Level 3)")
    parser.add_argument("--output", "-o", help="输出目录")
    parser.add_argument("--format", choices=["json", "markdown"], default="markdown",
                       help="输出格式")
    parser.add_argument("--quick", action="store_true", help="快速模式，仅显示摘要")
    
    args = parser.parse_args()
    
    checker = ProjectStatusChecker()
    
    # 自动选择级别
    if not args.level:
        if args.layer or args.check_similar:
            args.level = 1
        else:
            args.level = 2  # 默认完整性检查
    
    # 执行检查
    try:
        if args.level == 1:
            results = checker.level_1_check(args.layer, args.check_similar)
        elif args.level == 2:
            results = checker.level_2_check()
        elif args.level == 3:
            results = checker.level_3_check(args.expert_review)
        
        # 输出结果
        if args.quick:
            # 快速模式：只显示摘要
            issues_count = len(results.get("issues", []))
            if issues_count == 0:
                print("✅ 检查通过，未发现问题")
            else:
                print(f"⚠️ 发现 {issues_count} 个问题需要处理")
        else:
            # 详细输出
            if args.format == "json":
                print(json.dumps(results, indent=2, ensure_ascii=False))
            else:
                print(checker._generate_markdown_report(results))
        
        # 保存结果
        if args.output:
            checker.save_results(results, args.output)
        
        # 根据问题数量设置退出码
        exit_code = len(results.get("issues", []))
        sys.exit(min(exit_code, 3))  # 最大退出码为3
        
    except KeyboardInterrupt:
        print("\n⏹️ 用户中断检查")
        sys.exit(130)
    except Exception as e:
        print(f"❌ 检查过程中发生错误: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()