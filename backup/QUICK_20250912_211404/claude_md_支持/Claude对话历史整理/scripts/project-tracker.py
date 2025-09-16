#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
项目开发进展跟踪工具
功能：跟踪Claude协助开发的项目进展，生成里程碑报告
位置：scripts目录下的项目跟踪工具
"""

import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
import argparse
from typing import Dict, List, Any, Optional
import re

class ProjectTracker:
    def __init__(self):
        self.base_dir = Path(__file__).parent.parent  # Claude对话历史整理目录
        self.tracking_file = self.base_dir / "project_tracking.json"
        self.output_dir = self.base_dir / "output_directories" / "project_reports"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # 项目识别配置
        self.project_configs = {
            "量化交易系统": {
                "keywords": ["量化", "交易", "策略", "回测", "CZSC", "金融"],
                "milestones": [
                    "数据获取模块",
                    "策略框架搭建", 
                    "回测系统实现",
                    "风险控制模块",
                    "实盘交易接口",
                    "监控报警系统"
                ]
            },
            "数据管理系统": {
                "keywords": ["数据库", "存储", "MySQL", "ClickHouse", "Redis", "MinIO"],
                "milestones": [
                    "数据库设计",
                    "数据接口开发",
                    "数据清洗模块",
                    "数据同步机制", 
                    "备份恢复系统",
                    "性能优化"
                ]
            },
            "系统架构优化": {
                "keywords": ["架构", "设计", "重构", "优化", "模式", "框架"],
                "milestones": [
                    "架构设计",
                    "核心模块重构",
                    "接口标准化",
                    "性能优化",
                    "测试完善",
                    "文档更新"
                ]
            }
        }
        
    def load_tracking_data(self) -> Dict:
        """加载项目跟踪数据"""
        if self.tracking_file.exists():
            try:
                with open(self.tracking_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"❌ 读取跟踪数据失败: {e}")
                
        # 初始化跟踪数据结构
        return {
            "projects": {},
            "milestones": {},
            "daily_progress": {},
            "technical_decisions": [],
            "completed_tasks": [],
            "issues_encountered": [],
            "last_updated": datetime.now().isoformat()
        }
    
    def save_tracking_data(self, data: Dict) -> bool:
        """保存项目跟踪数据"""
        try:
            data["last_updated"] = datetime.now().isoformat()
            with open(self.tracking_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"❌ 保存跟踪数据失败: {e}")
            return False
    
    def identify_project_activity(self, content: str) -> List[str]:
        """识别内容中的项目活动"""
        identified_projects = []
        content_lower = content.lower()
        
        for project_name, config in self.project_configs.items():
            for keyword in config["keywords"]:
                if keyword in content_lower:
                    identified_projects.append(project_name)
                    break
                    
        return identified_projects
    
    def extract_milestones(self, content: str, project: str) -> List[str]:
        """从内容中提取里程碑相关信息"""
        milestones = []
        if project not in self.project_configs:
            return milestones
            
        content_lower = content.lower()
        project_milestones = self.project_configs[project]["milestones"]
        
        # 检查哪些里程碑在内容中被提及
        for milestone in project_milestones:
            if any(keyword in content_lower for keyword in milestone.lower().split()):
                milestones.append(milestone)
                
        # 寻找完成标志
        completion_patterns = [
            r'完成.*?([^。]*)',
            r'实现.*?([^。]*)',
            r'开发.*?([^。]*)',
            r'构建.*?([^。]*)'
        ]
        
        for pattern in completion_patterns:
            matches = re.findall(pattern, content)
            milestones.extend(matches)
            
        return milestones
    
    def update_project_status(self) -> Dict:
        """更新项目状态（基于最近的对话记录）"""
        tracking_data = self.load_tracking_data()
        
        # 从对话记录中分析项目进展
        claude_file = Path.home() / ".claude.json"
        if not claude_file.exists():
            print("❌ 未找到Claude对话记录文件")
            return tracking_data
        
        try:
            with open(claude_file, 'r', encoding='utf-8') as f:
                conversations = json.load(f)
        except Exception as e:
            print(f"❌ 读取对话记录失败: {e}")
            return tracking_data
        
        # 分析最近7天的对话
        cutoff_date = datetime.now() - timedelta(days=7)
        recent_activities = []
        
        for conv in conversations.get('conversations', []):
            for message in conv.get('messages', []):
                try:
                    msg_time = datetime.fromisoformat(message.get('created_at', '').replace('Z', '+00:00'))
                    if msg_time >= cutoff_date and message.get('role') in ['user', 'assistant']:
                        content = message.get('content', '')
                        if len(content) > 50:  # 过滤掉太短的消息
                            recent_activities.append({
                                'timestamp': message.get('created_at'),
                                'content': content,
                                'role': message.get('role')
                            })
                except:
                    continue
        
        print(f"📊 分析最近 {len(recent_activities)} 条活动记录...")
        
        # 更新项目状态
        for activity in recent_activities:
            content = activity['content']
            projects = self.identify_project_activity(content)
            
            for project in projects:
                if project not in tracking_data['projects']:
                    tracking_data['projects'][project] = {
                        'created_at': activity['timestamp'],
                        'last_activity': activity['timestamp'],
                        'activity_count': 0,
                        'milestones_completed': [],
                        'current_focus': [],
                        'issues': [],
                        'decisions': []
                    }
                
                # 更新项目信息
                project_data = tracking_data['projects'][project]
                project_data['last_activity'] = activity['timestamp']
                project_data['activity_count'] += 1
                
                # 提取里程碑信息
                milestones = self.extract_milestones(content, project)
                for milestone in milestones:
                    if milestone not in project_data['milestones_completed']:
                        project_data['milestones_completed'].append(milestone)
                        print(f"🎯 发现新里程碑: {project} - {milestone}")
                
                # 提取技术决策
                decision_patterns = [
                    r'决定使用([^，。\n]+)',
                    r'选择了([^，。\n]+)',
                    r'采用([^，。\n]+)方案'
                ]
                for pattern in decision_patterns:
                    matches = re.findall(pattern, content)
                    for match in matches:
                        decision = {
                            'timestamp': activity['timestamp'],
                            'decision': match.strip(),
                            'project': project
                        }
                        if decision not in tracking_data['technical_decisions']:
                            tracking_data['technical_decisions'].append(decision)
                            project_data['decisions'].append(match.strip())
                
                # 提取遇到的问题
                issue_patterns = [
                    r'遇到.*?问题.*?([^。\n]+)',
                    r'错误.*?([^。\n]+)',
                    r'异常.*?([^。\n]+)'
                ]
                for pattern in issue_patterns:
                    matches = re.findall(pattern, content)
                    for match in matches:
                        issue = {
                            'timestamp': activity['timestamp'],
                            'issue': match.strip(),
                            'project': project
                        }
                        if issue not in tracking_data['issues_encountered']:
                            tracking_data['issues_encountered'].append(issue)
                            project_data['issues'].append(match.strip())
        
        # 保存更新后的数据
        if self.save_tracking_data(tracking_data):
            print("✅ 项目状态更新完成")
        else:
            print("❌ 项目状态保存失败")
            
        return tracking_data
    
    def generate_milestone_report(self, tracking_data: Dict) -> str:
        """生成里程碑报告"""
        report = []
        report.append("# 🏆 项目里程碑报告\n\n")
        report.append(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        
        if not tracking_data.get('projects'):
            report.append("暂无项目数据。\n")
            return ''.join(report)
        
        # 按项目生成报告
        for project_name, project_data in tracking_data['projects'].items():
            report.append(f"## 📁 {project_name}\n\n")
            report.append(f"- **创建时间**: {project_data.get('created_at', 'N/A')}\n")
            report.append(f"- **最后活动**: {project_data.get('last_activity', 'N/A')}\n")
            report.append(f"- **活动次数**: {project_data.get('activity_count', 0)}\n\n")
            
            # 已完成里程碑
            milestones = project_data.get('milestones_completed', [])
            if milestones:
                report.append("### ✅ 已完成里程碑\n")
                for i, milestone in enumerate(milestones, 1):
                    report.append(f"{i}. {milestone}\n")
                report.append("\n")
            
            # 技术决策
            decisions = project_data.get('decisions', [])
            if decisions:
                report.append("### 🔧 技术决策\n")
                for i, decision in enumerate(decisions, 1):
                    report.append(f"{i}. {decision}\n")
                report.append("\n")
            
            # 遇到的问题
            issues = project_data.get('issues', [])
            if issues:
                report.append("### ⚠️ 遇到的问题\n")
                for i, issue in enumerate(issues, 1):
                    report.append(f"{i}. {issue}\n")
                report.append("\n")
            
            # 项目进度评估
            total_milestones = len(self.project_configs.get(project_name, {}).get('milestones', []))
            completed_milestones = len(milestones)
            if total_milestones > 0:
                progress = (completed_milestones / total_milestones) * 100
                report.append(f"### 📊 项目进度: {progress:.1f}% ({completed_milestones}/{total_milestones})\n\n")
            
            report.append("---\n\n")
        
        # 总体统计
        report.append("## 📈 总体统计\n\n")
        total_projects = len(tracking_data['projects'])
        total_milestones = sum(len(p.get('milestones_completed', [])) for p in tracking_data['projects'].values())
        total_decisions = len(tracking_data.get('technical_decisions', []))
        total_issues = len(tracking_data.get('issues_encountered', []))
        
        report.append(f"- **活跃项目数**: {total_projects}\n")
        report.append(f"- **完成里程碑数**: {total_milestones}\n")
        report.append(f"- **技术决策数**: {total_decisions}\n")
        report.append(f"- **遇到问题数**: {total_issues}\n")
        
        return ''.join(report)
    
    def export_summary(self, tracking_data: Dict) -> str:
        """导出项目总结"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        summary_file = self.output_dir / f"project_summary_{timestamp}.json"
        
        summary = {
            'export_time': datetime.now().isoformat(),
            'projects_overview': {},
            'global_stats': {
                'total_projects': len(tracking_data.get('projects', {})),
                'total_milestones': sum(len(p.get('milestones_completed', [])) for p in tracking_data.get('projects', {}).values()),
                'total_decisions': len(tracking_data.get('technical_decisions', [])),
                'total_issues': len(tracking_data.get('issues_encountered', []))
            },
            'detailed_data': tracking_data
        }
        
        # 生成项目概览
        for project_name, project_data in tracking_data.get('projects', {}).items():
            summary['projects_overview'][project_name] = {
                'status': 'active' if project_data.get('activity_count', 0) > 0 else 'inactive',
                'progress_score': len(project_data.get('milestones_completed', [])),
                'last_activity_days_ago': self._days_since(project_data.get('last_activity')),
                'key_achievements': project_data.get('milestones_completed', [])[:5]  # 前5个关键成就
            }
        
        try:
            with open(summary_file, 'w', encoding='utf-8') as f:
                json.dump(summary, f, ensure_ascii=False, indent=2)
            print(f"📄 项目总结已导出: {summary_file}")
            return str(summary_file)
        except Exception as e:
            print(f"❌ 导出失败: {e}")
            return ""
    
    def _days_since(self, timestamp_str: str) -> int:
        """计算距离指定时间的天数"""
        if not timestamp_str:
            return -1
        try:
            timestamp = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
            return (datetime.now(timestamp.tzinfo) - timestamp).days
        except:
            return -1

def main():
    parser = argparse.ArgumentParser(description="项目开发进展跟踪工具")
    parser.add_argument('--update-status', action='store_true', 
                       help='更新项目状态')
    parser.add_argument('--generate-report', action='store_true',
                       help='生成项目进展报告')
    parser.add_argument('--show-milestones', action='store_true',
                       help='显示里程碑信息')
    parser.add_argument('--export-summary', action='store_true',
                       help='导出项目总结')
    
    args = parser.parse_args()
    tracker = ProjectTracker()
    
    if args.update_status:
        print("🔄 更新项目状态...")
        tracking_data = tracker.update_project_status()
        
    elif args.generate_report:
        print("📊 生成项目进展报告...")
        tracking_data = tracker.load_tracking_data()
        report = tracker.generate_milestone_report(tracking_data)
        
        # 保存报告
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_file = tracker.output_dir / f"milestone_report_{timestamp}.md"
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report)
        
        print(f"📄 报告已生成: {report_file}")
        print("\n" + "="*50)
        print(report)
        
    elif args.show_milestones:
        print("🏆 项目里程碑概览...")
        tracking_data = tracker.load_tracking_data()
        
        if not tracking_data.get('projects'):
            print("暂无项目数据，请先运行 --update-status")
            return
            
        for project_name, project_data in tracking_data['projects'].items():
            milestones = project_data.get('milestones_completed', [])
            print(f"\n📁 {project_name}:")
            print(f"   活动次数: {project_data.get('activity_count', 0)}")
            print(f"   完成里程碑: {len(milestones)}")
            for milestone in milestones[:5]:  # 显示前5个
                print(f"   ✅ {milestone}")
            if len(milestones) > 5:
                print(f"   ... 还有 {len(milestones) - 5} 个里程碑")
                
    elif args.export_summary:
        print("📤 导出项目总结...")
        tracking_data = tracker.load_tracking_data()
        summary_file = tracker.export_summary(tracking_data)
        if summary_file:
            print("✅ 导出完成")
        
    else:
        print("请指定操作参数。使用 --help 查看帮助信息。")

if __name__ == "__main__":
    main()