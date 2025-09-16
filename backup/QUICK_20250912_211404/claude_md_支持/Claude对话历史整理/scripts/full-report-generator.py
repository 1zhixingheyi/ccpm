#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
完整分析报告生成工具
功能：整合所有分析数据，生成综合性的Claude对话管理报告
位置：scripts目录下的完整报告生成工具
"""

import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
import subprocess
import argparse
from typing import Dict, List, Any, Optional

class FullReportGenerator:
    def __init__(self):
        self.base_dir = Path(__file__).parent.parent  # Claude对话历史整理目录
        self.scripts_dir = self.base_dir / "scripts"
        self.output_dir = self.base_dir / "output_directories" / "comprehensive_reports"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        self.report_sections = [
            "执行摘要",
            "对话数据分析", 
            "项目进展报告",
            "知识图谱洞察",
            "技术决策历史",
            "问题解决记录",
            "工作效率分析",
            "改进建议"
        ]
    
    def run_conversation_analysis(self) -> Dict:
        """运行对话记录分析"""
        print("📊 执行对话记录分析...")
        
        try:
            # 运行对话解析工具
            result = subprocess.run([
                sys.executable, 
                str(self.scripts_dir / "conversation-parser.py"),
                "--mode", "latest",
                "--days", "30", 
                "--output", "json"
            ], capture_output=True, text=True, encoding='utf-8')
            
            if result.returncode == 0:
                print("✅ 对话分析完成")
                
                # 查找最新的分析文件
                analysis_files = list((self.base_dir / "output_directories" / "analysis_output").glob("claude_analysis_data_*.json"))
                if analysis_files:
                    latest_file = max(analysis_files, key=lambda f: f.stat().st_mtime)
                    with open(latest_file, 'r', encoding='utf-8') as f:
                        return json.load(f)
                        
        except Exception as e:
            print(f"⚠️ 对话分析执行失败: {e}")
        
        return {}
    
    def run_project_tracking(self) -> Dict:
        """运行项目跟踪分析"""
        print("🏆 执行项目进展跟踪...")
        
        try:
            # 更新项目状态
            subprocess.run([
                sys.executable,
                str(self.scripts_dir / "project-tracker.py"),
                "--update-status"
            ], check=True)
            
            # 读取跟踪数据
            tracking_file = self.base_dir / "project_tracking.json"
            if tracking_file.exists():
                with open(tracking_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
                    
        except Exception as e:
            print(f"⚠️ 项目跟踪执行失败: {e}")
        
        return {}
    
    def get_neo4j_insights(self) -> Dict:
        """获取Neo4j知识图谱洞察"""
        print("🧠 收集Neo4j知识图谱洞察...")
        
        try:
            # 尝试获取Neo4j统计
            result = subprocess.run([
                sys.executable,
                str(self.scripts_dir / "neo4j-query.py"),
                "--stats"
            ], capture_output=True, text=True, encoding='utf-8')
            
            if result.returncode == 0:
                print("✅ Neo4j洞察收集完成")
                return {
                    "neo4j_available": True,
                    "connection_status": "成功" if "error" not in result.stdout else "失败",
                    "last_sync": "最近同步状态"
                }
        except Exception as e:
            print(f"⚠️ Neo4j洞察收集失败: {e}")
        
        return {
            "neo4j_available": False,
            "connection_status": "未连接",
            "note": "Neo4j服务未启用或配置未完成"
        }
    
    def analyze_work_efficiency(self, conversation_data: Dict, project_data: Dict) -> Dict:
        """分析工作效率"""
        efficiency_data = {
            "daily_activity": {},
            "productivity_score": 0,
            "focus_areas": [],
            "time_distribution": {},
            "efficiency_trends": []
        }
        
        # 分析每日活动模式
        daily_activity = conversation_data.get('daily_activity', {})
        if daily_activity:
            efficiency_data["daily_activity"] = daily_activity
            
            # 计算生产力评分（基于活动频率和分布）
            total_days = len(daily_activity)
            total_messages = sum(daily_activity.values())
            
            if total_days > 0:
                avg_messages_per_day = total_messages / total_days
                efficiency_data["productivity_score"] = min(100, avg_messages_per_day * 10)
        
        # 识别关注焦点
        category_stats = conversation_data.get('category_stats', {})
        if category_stats:
            sorted_categories = sorted(category_stats.items(), key=lambda x: x[1], reverse=True)
            efficiency_data["focus_areas"] = [cat for cat, count in sorted_categories[:5]]
            
            # 时间分配分析
            total_messages = sum(category_stats.values())
            efficiency_data["time_distribution"] = {
                cat: round((count / total_messages) * 100, 1) 
                for cat, count in sorted_categories
            }
        
        # 分析效率趋势
        if len(daily_activity) >= 7:
            dates = sorted(daily_activity.keys())
            recent_week = dates[-7:]
            previous_week = dates[-14:-7] if len(dates) >= 14 else []
            
            recent_avg = sum(daily_activity.get(date, 0) for date in recent_week) / len(recent_week)
            
            if previous_week:
                previous_avg = sum(daily_activity.get(date, 0) for date in previous_week) / len(previous_week)
                trend = "上升" if recent_avg > previous_avg else "下降" if recent_avg < previous_avg else "稳定"
                efficiency_data["efficiency_trends"] = {
                    "trend": trend,
                    "recent_avg": round(recent_avg, 1),
                    "previous_avg": round(previous_avg, 1),
                    "change_percent": round((recent_avg - previous_avg) / previous_avg * 100, 1) if previous_avg > 0 else 0
                }
        
        return efficiency_data
    
    def generate_improvement_suggestions(self, all_data: Dict) -> List[str]:
        """生成改进建议"""
        suggestions = []
        
        conversation_data = all_data.get('conversation_analysis', {})
        project_data = all_data.get('project_tracking', {})
        efficiency_data = all_data.get('efficiency_analysis', {})
        
        # 基于对话数据的建议
        category_stats = conversation_data.get('category_stats', {})
        if category_stats:
            problem_solving = category_stats.get('问题解决', 0)
            total_messages = sum(category_stats.values())
            
            if total_messages > 0 and problem_solving / total_messages > 0.3:
                suggestions.append("🔧 问题解决占用较多时间，建议加强前期设计和测试，减少后期调试")
            
            if '技术开发' in category_stats and '系统架构' in category_stats:
                dev_ratio = category_stats.get('技术开发', 0) / category_stats.get('系统架构', 1)
                if dev_ratio > 3:
                    suggestions.append("🏗️ 建议增加架构设计时间，避免开发过程中频繁重构")
        
        # 基于项目数据的建议  
        projects = project_data.get('projects', {})
        if projects:
            inactive_projects = [name for name, data in projects.items() 
                               if data.get('activity_count', 0) < 5]
            
            if inactive_projects:
                suggestions.append(f"📁 发现 {len(inactive_projects)} 个低活跃度项目，建议评估是否需要重点关注或暂停")
            
            # 里程碑完成度分析
            avg_milestones = sum(len(p.get('milestones_completed', [])) for p in projects.values()) / len(projects)
            if avg_milestones < 3:
                suggestions.append("🎯 项目里程碑记录较少，建议设置更明确的阶段性目标")
        
        # 基于效率数据的建议
        productivity_score = efficiency_data.get('productivity_score', 0)
        if productivity_score < 50:
            suggestions.append("⚡ 整体生产力得分偏低，建议优化时间管理和工作流程")
        
        focus_areas = efficiency_data.get('focus_areas', [])
        if len(focus_areas) > 5:
            suggestions.append("🎯 关注点较为分散，建议集中精力处理2-3个核心项目")
        
        # Neo4j相关建议
        neo4j_data = all_data.get('neo4j_insights', {})
        if not neo4j_data.get('neo4j_available', False):
            suggestions.append("🧠 建议启用Neo4j知识图谱，可以更好地管理和关联项目知识")
        
        # 通用建议
        if not suggestions:
            suggestions.append("✨ 整体工作状态良好，继续保持当前的工作节奏和质量")
        
        suggestions.append("📚 定期回顾和总结，建立个人知识库，提升工作效率")
        suggestions.append("🔄 建议每周运行一次完整报告，跟踪进展和改进效果")
        
        return suggestions
    
    def generate_comprehensive_report(self, all_data: Dict) -> str:
        """生成综合报告"""
        report = []
        report.append("# 📊 Claude对话管理综合分析报告\n\n")
        report.append(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        report.append(f"**分析周期**: 最近30天\n")
        report.append(f"**报告版本**: v1.0\n\n")
        
        # 执行摘要
        report.append("## 🎯 执行摘要\n\n")
        
        conversation_data = all_data.get('conversation_analysis', {})
        project_data = all_data.get('project_tracking', {})
        efficiency_data = all_data.get('efficiency_analysis', {})
        
        total_messages = conversation_data.get('total_messages', 0)
        total_projects = len(project_data.get('projects', {}))
        productivity_score = efficiency_data.get('productivity_score', 0)
        
        report.append(f"- **对话消息总数**: {total_messages} 条\n")
        report.append(f"- **活跃项目数量**: {total_projects} 个\n")
        report.append(f"- **生产力评分**: {productivity_score:.1f}/100\n")
        report.append(f"- **数据覆盖范围**: {conversation_data.get('date_range', 'N/A')}\n\n")
        
        # 对话数据分析
        if conversation_data:
            report.append("## 💬 对话数据分析\n\n")
            
            category_stats = conversation_data.get('category_stats', {})
            if category_stats:
                report.append("### 📊 活动分类统计\n\n")
                for category, count in sorted(category_stats.items(), key=lambda x: x[1], reverse=True):
                    percentage = (count / total_messages) * 100 if total_messages > 0 else 0
                    report.append(f"- **{category}**: {count} 条 ({percentage:.1f}%)\n")
                report.append("\n")
            
            daily_activity = conversation_data.get('daily_activity', {})
            if daily_activity:
                report.append("### 📅 每日活动趋势\n\n")
                sorted_days = sorted(daily_activity.items())[-7:]  # 最近7天
                for date, count in sorted_days:
                    report.append(f"- **{date}**: {count} 条消息\n")
                report.append("\n")
        
        # 项目进展报告
        if project_data:
            report.append("## 🏆 项目进展报告\n\n")
            
            projects = project_data.get('projects', {})
            for project_name, project_info in projects.items():
                report.append(f"### 📁 {project_name}\n\n")
                
                milestones = project_info.get('milestones_completed', [])
                decisions = project_info.get('decisions', [])
                issues = project_info.get('issues', [])
                
                report.append(f"- **活动次数**: {project_info.get('activity_count', 0)}\n")
                report.append(f"- **完成里程碑**: {len(milestones)}\n")
                report.append(f"- **技术决策**: {len(decisions)}\n")
                report.append(f"- **遇到问题**: {len(issues)}\n")
                report.append(f"- **最后活动**: {project_info.get('last_activity', 'N/A')}\n\n")
                
                if milestones:
                    report.append("**主要里程碑**:\n")
                    for milestone in milestones[:5]:
                        report.append(f"  - ✅ {milestone}\n")
                    report.append("\n")
        
        # 知识图谱洞察
        neo4j_data = all_data.get('neo4j_insights', {})
        report.append("## 🧠 知识图谱状态\n\n")
        
        if neo4j_data.get('neo4j_available', False):
            report.append(f"- **连接状态**: {neo4j_data.get('connection_status', '未知')}\n")
            report.append(f"- **最后同步**: {neo4j_data.get('last_sync', '未知')}\n")
            report.append("- **功能状态**: 知识图谱正常运行\n\n")
        else:
            report.append("- **状态**: Neo4j知识图谱未启用\n")
            report.append("- **建议**: 启用Neo4j以获得更强的知识管理能力\n\n")
        
        # 工作效率分析
        if efficiency_data:
            report.append("## ⚡ 工作效率分析\n\n")
            
            report.append(f"- **生产力评分**: {efficiency_data.get('productivity_score', 0):.1f}/100\n")
            
            focus_areas = efficiency_data.get('focus_areas', [])
            if focus_areas:
                report.append("- **主要关注领域**:\n")
                for area in focus_areas:
                    report.append(f"  - {area}\n")
            
            time_distribution = efficiency_data.get('time_distribution', {})
            if time_distribution:
                report.append("\n- **时间分配**:\n")
                for area, percentage in list(time_distribution.items())[:5]:
                    report.append(f"  - {area}: {percentage}%\n")
            
            trends = efficiency_data.get('efficiency_trends', {})
            if trends:
                report.append(f"\n- **效率趋势**: {trends.get('trend', '未知')}\n")
                report.append(f"- **最近平均**: {trends.get('recent_avg', 0)} 条/天\n")
                
                if trends.get('change_percent'):
                    change = trends['change_percent']
                    direction = "增长" if change > 0 else "下降"
                    report.append(f"- **变化幅度**: {direction} {abs(change):.1f}%\n")
            
            report.append("\n")
        
        # 改进建议
        suggestions = all_data.get('improvement_suggestions', [])
        if suggestions:
            report.append("## 💡 改进建议\n\n")
            for i, suggestion in enumerate(suggestions, 1):
                report.append(f"{i}. {suggestion}\n")
            report.append("\n")
        
        # 报告结尾
        report.append("---\n\n")
        report.append("*本报告由Claude对话管理系统自动生成*\n")
        report.append(f"*生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*\n")
        
        return ''.join(report)
    
    def save_report(self, report_content: str, raw_data: Dict) -> tuple[str, str]:
        """保存报告和原始数据"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # 保存markdown报告
        report_file = self.output_dir / f"comprehensive_report_{timestamp}.md"
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report_content)
        
        # 保存原始数据
        data_file = self.output_dir / f"comprehensive_data_{timestamp}.json"
        with open(data_file, 'w', encoding='utf-8') as f:
            json.dump(raw_data, f, ensure_ascii=False, indent=2)
        
        return str(report_file), str(data_file)
    
    def generate_full_report(self):
        """生成完整的综合报告"""
        print("🚀 开始生成综合分析报告...\n")
        
        # 收集所有数据
        all_data = {}
        
        # 1. 对话记录分析
        all_data['conversation_analysis'] = self.run_conversation_analysis()
        
        # 2. 项目跟踪数据
        all_data['project_tracking'] = self.run_project_tracking()
        
        # 3. Neo4j洞察
        all_data['neo4j_insights'] = self.get_neo4j_insights()
        
        # 4. 工作效率分析
        all_data['efficiency_analysis'] = self.analyze_work_efficiency(
            all_data['conversation_analysis'], 
            all_data['project_tracking']
        )
        
        # 5. 改进建议
        all_data['improvement_suggestions'] = self.generate_improvement_suggestions(all_data)
        
        # 生成报告
        print("\n📝 生成综合报告...")
        report_content = self.generate_comprehensive_report(all_data)
        
        # 保存报告
        report_file, data_file = self.save_report(report_content, all_data)
        
        print(f"\n✅ 综合报告生成完成!")
        print(f"📄 报告文件: {report_file}")
        print(f"📊 数据文件: {data_file}")
        
        print("\n" + "="*60)
        print("📊 报告摘要预览:")
        print("="*60)
        
        # 显示报告前面部分作为预览
        lines = report_content.split('\n')
        preview_lines = []
        for line in lines[:50]:  # 显示前50行
            if line.startswith('# ') or line.startswith('## '):
                preview_lines.append(line)
            elif line.startswith('- **') and any(keyword in line for keyword in ['总数', '数量', '评分', '活跃']):
                preview_lines.append(line)
        
        for line in preview_lines:
            print(line)
        
        if len(lines) > 50:
            print(f"\n... 完整报告共 {len(lines)} 行，请查看生成的文件")

def main():
    parser = argparse.ArgumentParser(description="完整分析报告生成工具")
    parser.add_argument('--output-dir', type=str,
                       help='指定报告输出目录')
    
    args = parser.parse_args()
    
    generator = FullReportGenerator()
    
    if args.output_dir:
        generator.output_dir = Path(args.output_dir)
        generator.output_dir.mkdir(exist_ok=True)
    
    generator.generate_full_report()

if __name__ == "__main__":
    main()