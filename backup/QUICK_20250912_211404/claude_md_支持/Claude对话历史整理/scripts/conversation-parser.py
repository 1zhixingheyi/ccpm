#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
Claude对话记录解析工具
功能：解析.claude.json文件，提取项目开发进展信息
位置：scripts目录下的对话解析工具
"""

import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
import argparse
import re
from typing import Dict, List, Any, Optional

class ClaudeConversationParser:
    def __init__(self):
        self.claude_file = Path.home() / ".claude.json"
        # Claude Code JSONL文件目录
        self.claude_projects_dir = Path.home() / ".claude" / "projects"
        self.base_dir = Path(__file__).parent.parent  # 获取Claude对话历史整理目录
        self.output_dir = self.base_dir / "output_directories" / "analysis_output"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # 项目关键词识别模式
        self.project_patterns = {
            "量化交易": [r"量化", r"交易", r"策略", r"回测", r"CZSC", r"选股"],
            "技术开发": [r"代码", r"函数", r"class", r"def", r"实现", r"开发"],
            "数据库": [r"MySQL", r"ClickHouse", r"Redis", r"MinIO", r"数据库", r"存储"],
            "系统架构": [r"架构", r"设计", r"模式", r"框架", r"系统", r"集成"],
            "问题解决": [r"错误", r"bug", r"修复", r"解决", r"问题", r"调试"]
        }
        
    def load_conversations(self) -> Optional[Dict]:
        """加载Claude对话记录 - 优先使用JSONL文件"""
        # 尝试加载Claude Code JSONL文件
        jsonl_data = self.load_jsonl_conversations()
        if jsonl_data and jsonl_data.get('conversations'):
            return jsonl_data
            
        # 回退到传统JSON文件
        return self.load_json_conversations()
    
    def load_jsonl_conversations(self) -> Optional[Dict]:
        """加载Claude Code JSONL格式对话记录"""
        try:
            if not self.claude_projects_dir.exists():
                print(f"❌ 未找到Claude项目目录: {self.claude_projects_dir}")
                return None
            
            # 查找最新的项目目录（包含最多JSONL文件的目录）
            project_dirs = [d for d in self.claude_projects_dir.iterdir() if d.is_dir()]
            if not project_dirs:
                print("❌ 未找到任何项目目录")
                return None
            
            # 找到包含最多JSONL文件的目录
            best_dir = None
            max_jsonl_count = 0
            
            for proj_dir in project_dirs:
                jsonl_files = list(proj_dir.glob("*.jsonl"))
                if len(jsonl_files) > max_jsonl_count:
                    max_jsonl_count = len(jsonl_files)
                    best_dir = proj_dir
            
            if not best_dir or max_jsonl_count == 0:
                print("❌ 未找到JSONL文件")
                return None
                
            print(f"📖 正在读取项目目录: {best_dir.name}")
            print(f"📊 发现 {max_jsonl_count} 个JSONL对话文件")
            
            # 加载所有JSONL文件
            conversations = []
            total_messages = 0
            
            jsonl_files = list(best_dir.glob("*.jsonl"))
            # 按修改时间排序，最新的在前
            jsonl_files.sort(key=lambda f: f.stat().st_mtime, reverse=True)
            
            # 只处理最近的20个文件，避免超时
            jsonl_files = jsonl_files[:20]
            print(f"📝 处理最近的 {len(jsonl_files)} 个文件")
            
            for jsonl_file in jsonl_files:
                try:
                    conv_data = self.parse_jsonl_file(jsonl_file)
                    if conv_data:
                        conversations.append(conv_data)
                        total_messages += conv_data.get('message_count', 0)
                except Exception as e:
                    print(f"⚠️ 跳过文件 {jsonl_file.name}: {e}")
                    continue
            
            print(f"✅ 成功加载 {len(conversations)} 个对话，共 {total_messages} 条消息")
            
            return {
                'conversations': conversations,
                'source': 'claude_code_jsonl',
                'source_dir': str(best_dir),
                'total_conversations': len(conversations),
                'total_messages': total_messages
            }
            
        except Exception as e:
            print(f"❌ 读取JSONL对话记录失败: {e}")
            return None
    
    def parse_jsonl_file(self, jsonl_file: Path) -> Optional[Dict]:
        """解析单个JSONL文件"""
        try:
            messages = []
            conversation_id = jsonl_file.stem
            
            with open(jsonl_file, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line:
                        continue
                    
                    try:
                        message_data = json.loads(line)
                        messages.append(message_data)
                    except json.JSONDecodeError as e:
                        print(f"⚠️ JSON解析错误 {jsonl_file.name}:{line_num}: {e}")
                        continue
            
            if not messages:
                return None
            
            # 构造对话数据结构
            first_message = messages[0] if messages else {}
            last_message = messages[-1] if messages else {}
            
            return {
                'id': conversation_id,
                'name': first_message.get('content', '')[:50] + '...' if first_message.get('content') else 'Untitled',
                'created_at': first_message.get('timestamp', ''),
                'updated_at': last_message.get('timestamp', ''),
                'messages': messages,
                'message_count': len(messages),
                'file_size': jsonl_file.stat().st_size,
                'source_file': str(jsonl_file)
            }
            
        except Exception as e:
            print(f"❌ 解析JSONL文件失败 {jsonl_file}: {e}")
            return None
    
    def load_json_conversations(self) -> Optional[Dict]:
        """加载传统JSON格式对话记录"""
        try:
            if not self.claude_file.exists():
                print(f"❌ 未找到对话记录文件: {self.claude_file}")
                return None
                
            print(f"📖 正在读取对话记录: {self.claude_file}")
            with open(self.claude_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            print(f"✅ 成功加载 {len(data.get('conversations', []))} 条对话记录")
            return data
        except Exception as e:
            print(f"❌ 读取对话记录失败: {e}")
            return None
    
    def categorize_conversation(self, content: str) -> List[str]:
        """根据内容对对话进行分类"""
        categories = []
        content_lower = content.lower()
        
        for category, patterns in self.project_patterns.items():
            for pattern in patterns:
                if re.search(pattern, content_lower):
                    categories.append(category)
                    break
                    
        return categories if categories else ["其他"]
    
    def extract_message_content(self, message: Dict) -> str:
        """从不同格式的消息中提取内容"""
        # JSONL格式：message.message.content
        if 'message' in message and isinstance(message['message'], dict):
            msg_content = message['message'].get('content', '')
            
            # 如果content是列表（Claude API格式）
            if isinstance(msg_content, list):
                text_parts = []
                for part in msg_content:
                    if isinstance(part, dict) and part.get('type') == 'text':
                        text_parts.append(part.get('text', ''))
                return ' '.join(text_parts)
            
            # 如果content是字符串
            elif isinstance(msg_content, str):
                return msg_content
        
        # 传统JSON格式：直接的content字段
        if 'content' in message:
            return message.get('content', '')
        
        return ''
    
    def extract_project_info(self, message: Dict) -> Dict:
        """从消息中提取项目相关信息"""
        content = self.extract_message_content(message)
        timestamp = message.get('timestamp') or message.get('created_at', '')
        
        # 提取文件操作
        file_operations = []
        file_patterns = [
            r'写入文件[：:]?\s*([^\n]+)',
            r'创建文件[：:]?\s*([^\n]+)', 
            r'修改文件[：:]?\s*([^\n]+)',
            r'读取文件[：:]?\s*([^\n]+)',
        ]
        for pattern in file_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            file_operations.extend(matches)
        
        # 提取技术决策
        tech_decisions = []
        decision_patterns = [
            r'决定使用[：:]?\s*([^\n]+)',
            r'选择[：:]?\s*([^\n]+)(?:方案|技术|框架)',
            r'采用[：:]?\s*([^\n]+)(?:方案|架构|模式)',
        ]
        for pattern in decision_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            tech_decisions.extend(matches)
        
        # 提取遇到的问题
        problems = []
        problem_patterns = [
            r'错误[：:]?\s*([^\n]+)',
            r'问题[：:]?\s*([^\n]+)',
            r'失败[：:]?\s*([^\n]+)',
            r'异常[：:]?\s*([^\n]+)',
        ]
        for pattern in problem_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            problems.extend(matches)
        
        return {
            'timestamp': timestamp,
            'content_length': len(content),
            'categories': self.categorize_conversation(content),
            'file_operations': file_operations,
            'tech_decisions': tech_decisions,
            'problems': problems,
            'keywords': self.extract_keywords(content)
        }
    
    def extract_keywords(self, content: str) -> List[str]:
        """提取关键词"""
        tech_keywords = [
            'Python', 'JavaScript', 'TypeScript', 'React', 'Vue', 'Node.js',
            'MySQL', 'Redis', 'MongoDB', 'PostgreSQL', 'ClickHouse',
            'Docker', 'Kubernetes', 'AWS', 'Azure', 'GCP',
            'Git', 'GitHub', 'CI/CD', 'DevOps',
            '量化交易', '算法交易', '回测', '策略', 'CZSC'
        ]
        
        keywords = []
        content_lower = content.lower()
        for keyword in tech_keywords:
            if keyword.lower() in content_lower:
                keywords.append(keyword)
                
        return keywords
    
    def analyze_recent_conversations(self, days: int = 7) -> Dict:
        """分析最近几天的对话"""
        data = self.load_conversations()
        if not data:
            return {}
        
        from datetime import timezone
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=days)
        recent_conversations = []
        
        print(f"📅 过滤时间点: {cutoff_date.strftime('%Y-%m-%d %H:%M:%S')}")
        
        for conv in data.get('conversations', []):
            for message in conv.get('messages', []):
                try:
                    # 支持不同的时间戳字段
                    timestamp = message.get('timestamp') or message.get('created_at', '')
                    if timestamp:
                        msg_time = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                        if msg_time >= cutoff_date:
                            recent_conversations.append(message)
                        else:
                            # 调试：显示被过滤的消息时间
                            if len(recent_conversations) < 3:  # 只显示前3个被过滤的
                                print(f"  过滤消息: {msg_time.strftime('%Y-%m-%d %H:%M:%S')} < {cutoff_date.strftime('%Y-%m-%d %H:%M:%S')}")
                except Exception as e:
                    print(f"  时间戳解析错误: {timestamp} - {e}")
                    continue
        
        print(f"📊 过滤后消息数: {len(recent_conversations)}")
        
        # 统计分析
        analysis = {
            'total_messages': len(recent_conversations),
            'date_range': f"{cutoff_date.strftime('%Y-%m-%d')} 至 {datetime.now().strftime('%Y-%m-%d')}",
            'category_stats': {},
            'daily_activity': {},
            'project_progress': [],
            'technical_decisions': [],
            'encountered_problems': [],
            'file_operations': []
        }
        
        print(f"🔍 开始分析 {len(recent_conversations)} 条最近消息...")
        
        # 逐条分析消息
        for i, message in enumerate(recent_conversations):
            project_info = self.extract_project_info(message)
            if i < 5:  # 调试前5条消息
                content = self.extract_message_content(message)
                print(f"  消息{i+1}: 内容长度={len(content)}, 分类={project_info.get('categories', [])}")
                if len(content) > 0:
                    print(f"    内容预览: {content[:50]}...")
            
            # 统计分类
            for category in project_info['categories']:
                analysis['category_stats'][category] = analysis['category_stats'].get(category, 0) + 1
            
            # 统计每日活动
            try:
                date_key = datetime.fromisoformat(message.get('created_at', '').replace('Z', '+00:00')).strftime('%Y-%m-%d')
                analysis['daily_activity'][date_key] = analysis['daily_activity'].get(date_key, 0) + 1
            except:
                pass
            
            # 收集项目进展信息
            if project_info['file_operations']:
                analysis['file_operations'].extend(project_info['file_operations'])
            
            if project_info['tech_decisions']:
                analysis['technical_decisions'].extend(project_info['tech_decisions'])
                
            if project_info['problems']:
                analysis['encountered_problems'].extend(project_info['problems'])
        
        return analysis
    
    def generate_progress_report(self, analysis: Dict) -> str:
        """生成项目进展报告"""
        report = []
        report.append("# 📊 Claude对话分析报告\n")
        report.append(f"**分析时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        report.append(f"**数据范围**: {analysis.get('date_range', 'N/A')}\n")
        report.append(f"**消息总数**: {analysis.get('total_messages', 0)}\n\n")
        
        # 活动分类统计
        report.append("## 🏷️ 活动分类统计\n")
        for category, count in sorted(analysis.get('category_stats', {}).items(), key=lambda x: x[1], reverse=True):
            report.append(f"- **{category}**: {count} 条消息\n")
        report.append("\n")
        
        # 每日活动统计
        report.append("## 📅 每日活动统计\n")
        for date, count in sorted(analysis.get('daily_activity', {}).items()):
            report.append(f"- **{date}**: {count} 条消息\n")
        report.append("\n")
        
        # 文件操作记录
        if analysis.get('file_operations'):
            report.append("## 📁 文件操作记录\n")
            for i, operation in enumerate(set(analysis['file_operations'][:20]), 1):
                report.append(f"{i}. {operation}\n")
            report.append("\n")
        
        # 技术决策记录
        if analysis.get('technical_decisions'):
            report.append("## 🔧 技术决策记录\n")
            for i, decision in enumerate(set(analysis['technical_decisions'][:20]), 1):
                report.append(f"{i}. {decision}\n")
            report.append("\n")
        
        # 遇到的问题
        if analysis.get('encountered_problems'):
            report.append("## ⚠️ 遇到的问题\n")
            for i, problem in enumerate(set(analysis['encountered_problems'][:20]), 1):
                report.append(f"{i}. {problem}\n")
            report.append("\n")
        
        return ''.join(report)
    
    def save_analysis_report(self, report: str) -> str:
        """保存分析报告"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_file = self.output_dir / f"claude_analysis_report_{timestamp}.md"
        
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report)
        
        print(f"📄 分析报告已保存: {report_file}")
        return str(report_file)
    
    def export_json_data(self, analysis: Dict) -> str:
        """导出JSON格式的分析数据"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        json_file = self.output_dir / f"claude_analysis_data_{timestamp}.json"
        
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(analysis, f, ensure_ascii=False, indent=2)
        
        print(f"📊 分析数据已保存: {json_file}")
        return str(json_file)

def main():
    parser = argparse.ArgumentParser(description="Claude对话记录解析工具")
    parser.add_argument('--mode', choices=['latest', 'full', 'custom'], default='latest',
                      help='分析模式: latest(最近7天), full(全部), custom(自定义)')
    parser.add_argument('--days', type=int, default=7,
                      help='分析最近N天的数据(仅在latest和custom模式下有效)')
    parser.add_argument('--output', choices=['report', 'json', 'both'], default='both',
                      help='输出格式: report(报告), json(数据), both(两者)')
    
    args = parser.parse_args()
    
    parser_tool = ClaudeConversationParser()
    
    print(f"🚀 开始分析Claude对话记录...")
    
    # 执行分析
    if args.mode == 'latest':
        analysis = parser_tool.analyze_recent_conversations(args.days)
    elif args.mode == 'custom':
        analysis = parser_tool.analyze_recent_conversations(args.days)
    else:  # full mode
        print("⚠️ 全量分析功能待开发，当前使用最近30天数据")
        analysis = parser_tool.analyze_recent_conversations(30)
    
    if not analysis:
        print("❌ 分析失败，请检查数据文件")
        return
    
    # 生成输出
    if args.output in ['report', 'both']:
        report = parser_tool.generate_progress_report(analysis)
        report_file = parser_tool.save_analysis_report(report)
        print(f"✅ 报告生成完成: {report_file}")
    
    if args.output in ['json', 'both']:
        json_file = parser_tool.export_json_data(analysis)
        print(f"✅ 数据导出完成: {json_file}")
    
    print("\n📊 分析摘要:")
    print(f"   消息总数: {analysis.get('total_messages', 0)}")
    print(f"   活动分类: {len(analysis.get('category_stats', {}))}")
    print(f"   技术决策: {len(set(analysis.get('technical_decisions', [])))}")
    print(f"   文件操作: {len(set(analysis.get('file_operations', [])))}")
    print(f"   发现问题: {len(set(analysis.get('encountered_problems', [])))}")

if __name__ == "__main__":
    main()