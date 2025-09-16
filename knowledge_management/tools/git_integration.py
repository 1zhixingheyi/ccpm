#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: git_integration.py
Author: 量化交易系统 - Git知识集成管理器
Created: 2025-09-11
Version: 1.0.0

Description:
    Git版本控制与知识管理系统集成
    1. 分析Git提交历史和变更
    2. 关联提交信息到知识图谱
    3. 提取代码变更的语义信息
    4. 生成开发活动报告
    5. 自动创建开发日志
"""

import os
import sys
import json
import logging
import subprocess
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
import re
from neo4j import GraphDatabase

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.neo4j_config import get_neo4j_config

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

@dataclass
class GitCommit:
    """Git提交信息数据结构"""
    hash: str
    author: str
    date: datetime
    message: str
    files_changed: List[str]
    insertions: int
    deletions: int
    commit_type: str = ""
    scope: str = ""
    description: str = ""

@dataclass
class FileChange:
    """文件变更信息"""
    file_path: str
    change_type: str  # A(added), M(modified), D(deleted), R(renamed)
    insertions: int
    deletions: int

class GitKnowledgeIntegrator:
    """Git与知识管理系统集成器"""
    
    def __init__(self, repo_path: str = None):
        self.repo_path = Path(repo_path) if repo_path else PROJECT_ROOT
        self.conventional_commit_pattern = re.compile(
            r'^(?P<type>feat|fix|docs|style|refactor|test|chore|perf|ci|build|revert)'
            r'(?:\((?P<scope>.+?)\))?'
            r'(?P<breaking>!)?'
            r': (?P<description>.+)$'
        )
        
    def get_git_log(self, since: str = "1 month ago", limit: int = 100) -> List[GitCommit]:
        """获取Git提交日志"""
        try:
            # 获取提交基本信息
            cmd = [
                'git', 'log', 
                f'--since="{since}"',
                f'--max-count={limit}',
                '--pretty=format:%H|%an|%ad|%s',
                '--date=iso'
            ]
            
            result = subprocess.run(cmd, cwd=self.repo_path, capture_output=True, text=True, encoding='utf-8')
            if result.returncode != 0:
                logger.error(f"Git日志获取失败: {result.stderr}")
                return []
            
            commits = []
            for line in result.stdout.strip().split('\n'):
                if not line:
                    continue
                    
                parts = line.split('|', 3)
                if len(parts) < 4:
                    continue
                
                commit_hash = parts[0]
                author = parts[1]
                date_str = parts[2]
                message = parts[3]
                
                # 解析日期
                try:
                    commit_date = datetime.fromisoformat(date_str.replace(' ', 'T'))
                except:
                    commit_date = datetime.now()
                
                # 获取文件变更信息
                files_changed, insertions, deletions = self._get_commit_changes(commit_hash)
                
                # 解析Conventional Commits格式
                commit_type, scope, description = self._parse_conventional_commit(message)
                
                commit = GitCommit(
                    hash=commit_hash,
                    author=author,
                    date=commit_date,
                    message=message,
                    files_changed=files_changed,
                    insertions=insertions,
                    deletions=deletions,
                    commit_type=commit_type,
                    scope=scope,
                    description=description
                )
                
                commits.append(commit)
            
            logger.info(f"获取到{len(commits)}个提交记录")
            return commits
            
        except Exception as e:
            logger.error(f"获取Git日志失败: {e}")
            return []
    
    def _get_commit_changes(self, commit_hash: str) -> Tuple[List[str], int, int]:
        """获取提交的文件变更信息"""
        try:
            # 获取变更统计
            cmd = ['git', 'show', '--stat', '--format=', commit_hash]
            result = subprocess.run(cmd, cwd=self.repo_path, capture_output=True, text=True, encoding='utf-8')
            
            files_changed = []
            total_insertions = 0
            total_deletions = 0
            
            if result.returncode == 0:
                for line in result.stdout.strip().split('\n'):
                    if '|' in line and ('+' in line or '-' in line):
                        # 解析文件变更行，格式类似: "file.py | 10 +++++-----"
                        parts = line.split('|')
                        if len(parts) >= 2:
                            file_path = parts[0].strip()
                            files_changed.append(file_path)
                            
                            # 简单统计插入和删除行数
                            stats = parts[1].strip()
                            plus_count = stats.count('+')
                            minus_count = stats.count('-')
                            total_insertions += plus_count
                            total_deletions += minus_count
            
            return files_changed, total_insertions, total_deletions
            
        except Exception as e:
            logger.error(f"获取提交变更信息失败: {e}")
            return [], 0, 0
    
    def _parse_conventional_commit(self, message: str) -> Tuple[str, str, str]:
        """解析Conventional Commits格式的提交信息"""
        match = self.conventional_commit_pattern.match(message)
        if match:
            return (
                match.group('type'),
                match.group('scope') or '',
                match.group('description')
            )
        else:
            # 如果不是标准格式，尝试简单分类
            message_lower = message.lower()
            if any(keyword in message_lower for keyword in ['fix', 'bug', 'error']):
                return 'fix', '', message
            elif any(keyword in message_lower for keyword in ['feat', 'add', 'new']):
                return 'feat', '', message
            elif any(keyword in message_lower for keyword in ['doc', 'readme', 'comment']):
                return 'docs', '', message
            elif any(keyword in message_lower for keyword in ['refactor', 'clean', 'optimize']):
                return 'refactor', '', message
            else:
                return 'other', '', message
    
    def sync_commits_to_neo4j(self, commits: List[GitCommit]) -> Dict[str, Any]:
        """将Git提交信息同步到Neo4j知识图谱"""
        try:
            config = get_neo4j_config()
            results = {
                "processed_commits": 0,
                "created_nodes": 0,
                "created_relationships": 0,
                "errors": []
            }
            
            with GraphDatabase.driver(config.uri, auth=(config.user, config.password)) as driver:
                with driver.session() as session:
                    for commit in commits:
                        try:
                            # 检查提交是否已存在
                            existing = session.run(
                                "MATCH (c:Commit {hash: $hash}) RETURN c",
                                hash=commit.hash
                            ).single()
                            
                            if existing:
                                continue  # 跳过已存在的提交
                            
                            # 创建提交节点
                            commit_node = session.run("""
                                CREATE (c:Commit {
                                    hash: $hash,
                                    author: $author,
                                    date: $date,
                                    message: $message,
                                    commit_type: $commit_type,
                                    scope: $scope,
                                    description: $description,
                                    insertions: $insertions,
                                    deletions: $deletions,
                                    files_count: $files_count,
                                    created_at: $created_at
                                })
                                RETURN c
                            """, 
                                hash=commit.hash,
                                author=commit.author,
                                date=commit.date.isoformat(),
                                message=commit.message,
                                commit_type=commit.commit_type,
                                scope=commit.scope,
                                description=commit.description,
                                insertions=commit.insertions,
                                deletions=commit.deletions,
                                files_count=len(commit.files_changed),
                                created_at=datetime.now().isoformat()
                            ).single()
                            
                            results["created_nodes"] += 1
                            
                            # 关联到相关文件
                            for file_path in commit.files_changed:
                                # 查找或创建文件节点
                                file_result = session.run("""
                                    MERGE (f:File {path: $path})
                                    ON CREATE SET 
                                        f.name = $name,
                                        f.extension = $extension,
                                        f.created_at = $created_at
                                    RETURN f
                                """,
                                    path=file_path,
                                    name=Path(file_path).name,
                                    extension=Path(file_path).suffix,
                                    created_at=datetime.now().isoformat()
                                )
                                
                                # 创建提交到文件的关系
                                session.run("""
                                    MATCH (c:Commit {hash: $commit_hash})
                                    MATCH (f:File {path: $file_path})
                                    MERGE (c)-[:MODIFIES]->(f)
                                """,
                                    commit_hash=commit.hash,
                                    file_path=file_path
                                )
                                
                                results["created_relationships"] += 1
                            
                            # 关联到模块（基于文件路径）
                            self._link_commit_to_modules(session, commit)
                            
                            # 关联到作者
                            self._link_commit_to_author(session, commit)
                            
                            results["processed_commits"] += 1
                            
                        except Exception as e:
                            error_msg = f"处理提交{commit.hash}失败: {str(e)}"
                            logger.error(error_msg)
                            results["errors"].append(error_msg)
            
            logger.info(f"✅ Git提交同步完成: {results}")
            return results
            
        except Exception as e:
            logger.error(f"❌ Git提交同步失败: {e}")
            return {"success": False, "error": str(e)}
    
    def _link_commit_to_modules(self, session, commit: GitCommit):
        """将提交关联到模块"""
        # 分析文件路径确定所属模块
        modules = set()
        for file_path in commit.files_changed:
            path_parts = Path(file_path).parts
            if len(path_parts) > 1:
                # 提取顶级目录作为模块名
                module_name = path_parts[0]
                if module_name.startswith('L_') or module_name in ['shared', 'config', 'scripts']:
                    modules.add(module_name)
        
        # 为每个模块创建关系
        for module_name in modules:
            session.run("""
                MERGE (m:Module {name: $module_name})
                WITH m
                MATCH (c:Commit {hash: $commit_hash})
                MERGE (c)-[:AFFECTS_MODULE]->(m)
            """,
                module_name=module_name,
                commit_hash=commit.hash
            )
    
    def _link_commit_to_author(self, session, commit: GitCommit):
        """将提交关联到作者"""
        session.run("""
            MERGE (a:Developer {name: $author})
            WITH a
            MATCH (c:Commit {hash: $commit_hash})
            MERGE (a)-[:AUTHORED]->(c)
        """,
            author=commit.author,
            commit_hash=commit.hash
        )
    
    def generate_development_report(self, since: str = "1 month ago") -> Dict[str, Any]:
        """生成开发活动报告"""
        try:
            commits = self.get_git_log(since=since)
            
            # 统计分析
            stats = {
                "period": since,
                "total_commits": len(commits),
                "total_files_changed": sum(len(c.files_changed) for c in commits),
                "total_insertions": sum(c.insertions for c in commits),
                "total_deletions": sum(c.deletions for c in commits),
                "authors": {},
                "commit_types": {},
                "most_active_files": {},
                "daily_activity": {},
                "module_activity": {}
            }
            
            # 按作者统计
            for commit in commits:
                author = commit.author
                if author not in stats["authors"]:
                    stats["authors"][author] = {
                        "commits": 0,
                        "insertions": 0,
                        "deletions": 0,
                        "files_changed": 0
                    }
                
                stats["authors"][author]["commits"] += 1
                stats["authors"][author]["insertions"] += commit.insertions
                stats["authors"][author]["deletions"] += commit.deletions
                stats["authors"][author]["files_changed"] += len(commit.files_changed)
            
            # 按提交类型统计
            for commit in commits:
                commit_type = commit.commit_type or "other"
                stats["commit_types"][commit_type] = stats["commit_types"].get(commit_type, 0) + 1
            
            # 按文件统计
            for commit in commits:
                for file_path in commit.files_changed:
                    stats["most_active_files"][file_path] = stats["most_active_files"].get(file_path, 0) + 1
            
            # 按日期统计
            for commit in commits:
                date_key = commit.date.strftime("%Y-%m-%d")
                if date_key not in stats["daily_activity"]:
                    stats["daily_activity"][date_key] = {
                        "commits": 0,
                        "insertions": 0,
                        "deletions": 0
                    }
                stats["daily_activity"][date_key]["commits"] += 1
                stats["daily_activity"][date_key]["insertions"] += commit.insertions
                stats["daily_activity"][date_key]["deletions"] += commit.deletions
            
            # 按模块统计
            for commit in commits:
                for file_path in commit.files_changed:
                    module = Path(file_path).parts[0] if Path(file_path).parts else "root"
                    if module not in stats["module_activity"]:
                        stats["module_activity"][module] = {
                            "commits": 0,
                            "files": set()
                        }
                    stats["module_activity"][module]["commits"] += 1
                    stats["module_activity"][module]["files"].add(file_path)
            
            # 转换set为list以便JSON序列化
            for module_data in stats["module_activity"].values():
                module_data["files"] = len(module_data["files"])
            
            # 生成报告摘要
            stats["summary"] = self._generate_report_summary(stats, commits)
            
            logger.info("✅ 开发活动报告生成完成")
            return stats
            
        except Exception as e:
            logger.error(f"❌ 生成开发活动报告失败: {e}")
            return {"error": str(e)}
    
    def _generate_report_summary(self, stats: Dict, commits: List[GitCommit]) -> Dict[str, str]:
        """生成报告摘要"""
        summary = {}
        
        # 最活跃的开发者
        if stats["authors"]:
            most_active_author = max(stats["authors"].items(), key=lambda x: x[1]["commits"])
            summary["most_active_developer"] = f"{most_active_author[0]} ({most_active_author[1]['commits']} commits)"
        
        # 最常见的提交类型
        if stats["commit_types"]:
            most_common_type = max(stats["commit_types"].items(), key=lambda x: x[1])
            summary["most_common_commit_type"] = f"{most_common_type[0]} ({most_common_type[1]} commits)"
        
        # 最活跃的文件
        if stats["most_active_files"]:
            most_active_file = max(stats["most_active_files"].items(), key=lambda x: x[1])
            summary["most_active_file"] = f"{most_active_file[0]} ({most_active_file[1]} changes)"
        
        # 代码变更总结
        summary["code_changes"] = f"+{stats['total_insertions']} -{stats['total_deletions']} lines"
        
        # 开发节奏
        daily_avg = stats["total_commits"] / max(len(stats["daily_activity"]), 1)
        summary["development_pace"] = f"{daily_avg:.1f} commits per day"
        
        return summary
    
    def create_development_log(self, since: str = "1 week ago") -> str:
        """创建开发日志文档"""
        try:
            commits = self.get_git_log(since=since)
            report = self.generate_development_report(since=since)
            
            # 生成Markdown格式的开发日志
            log_content = f"""# 开发日志

**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  
**统计周期**: {since}

## 📊 统计概览

- **总提交数**: {report['total_commits']}
- **变更文件数**: {report['total_files_changed']}
- **代码变更**: +{report['total_insertions']} -{report['total_deletions']} 行
- **参与开发者**: {len(report['authors'])}

## 👥 开发者贡献

| 开发者 | 提交数 | 新增行数 | 删除行数 | 变更文件数 |
|--------|--------|----------|----------|------------|
"""
            
            for author, stats in sorted(report['authors'].items(), key=lambda x: x[1]['commits'], reverse=True):
                log_content += f"| {author} | {stats['commits']} | {stats['insertions']} | {stats['deletions']} | {stats['files_changed']} |\n"
            
            log_content += f"""
## 📈 提交类型分布

"""
            for commit_type, count in sorted(report['commit_types'].items(), key=lambda x: x[1], reverse=True):
                log_content += f"- **{commit_type}**: {count} 次\n"
            
            log_content += f"""
## 📂 模块活跃度

"""
            for module, activity in sorted(report['module_activity'].items(), key=lambda x: x[1]['commits'], reverse=True):
                log_content += f"- **{module}**: {activity['commits']} 次提交, {activity['files']} 个文件\n"
            
            log_content += f"""
## 📝 重要提交记录

"""
            # 显示最近的重要提交
            important_commits = [c for c in commits[:20] if c.commit_type in ['feat', 'fix', 'refactor']]
            for commit in important_commits:
                log_content += f"- **[{commit.commit_type.upper()}]** {commit.description} - *{commit.author}* ({commit.date.strftime('%m-%d %H:%M')})\n"
                if commit.files_changed:
                    log_content += f"  - 影响文件: {', '.join(commit.files_changed[:3])}\n"
                    if len(commit.files_changed) > 3:
                        log_content += f"  - 等{len(commit.files_changed)}个文件\n"
            
            log_content += f"""
## 📋 总结

{report.get('summary', {}).get('most_active_developer', 'N/A')} 是本周期最活跃的开发者。
主要工作集中在 {report.get('summary', {}).get('most_common_commit_type', 'N/A')} 类型的开发上。
代码库整体呈现 {report.get('summary', {}).get('development_pace', 'N/A')} 的开发节奏。

---
*由Git知识集成系统自动生成*
"""
            
            # 保存开发日志
            log_dir = Path("E:/AI/知识库/量化交易/05_项目管理/开发日志")
            log_dir.mkdir(parents=True, exist_ok=True)
            
            log_file = log_dir / f"开发日志_{datetime.now().strftime('%Y%m%d')}.md"
            with open(log_file, 'w', encoding='utf-8') as f:
                f.write(log_content)
            
            logger.info(f"✅ 开发日志已保存: {log_file}")
            return str(log_file)
            
        except Exception as e:
            logger.error(f"❌ 创建开发日志失败: {e}")
            return ""
    
    def analyze_commit_trends(self, days: int = 30) -> Dict[str, Any]:
        """分析提交趋势"""
        try:
            commits = self.get_git_log(since=f"{days} days ago", limit=1000)
            
            # 按时间段分析趋势
            trends = {
                "period_days": days,
                "total_commits": len(commits),
                "trend_analysis": {},
                "productivity_patterns": {},
                "quality_metrics": {}
            }
            
            # 时间趋势分析
            if commits:
                # 按周分组
                weekly_stats = {}
                for commit in commits:
                    week_key = commit.date.strftime("%Y-W%W")
                    if week_key not in weekly_stats:
                        weekly_stats[week_key] = {"commits": 0, "quality_score": 0}
                    weekly_stats[week_key]["commits"] += 1
                    
                    # 简单的质量评分（基于提交信息长度和类型）
                    quality_score = self._calculate_commit_quality(commit)
                    weekly_stats[week_key]["quality_score"] += quality_score
                
                # 计算平均值和趋势
                weeks = sorted(weekly_stats.keys())
                if len(weeks) >= 2:
                    recent_avg = sum(weekly_stats[w]["commits"] for w in weeks[-2:]) / 2
                    earlier_avg = sum(weekly_stats[w]["commits"] for w in weeks[:-2]) / max(len(weeks) - 2, 1)
                    
                    trend_direction = "increasing" if recent_avg > earlier_avg else "decreasing"
                    trend_magnitude = abs(recent_avg - earlier_avg) / max(earlier_avg, 1)
                    
                    trends["trend_analysis"] = {
                        "direction": trend_direction,
                        "magnitude": f"{trend_magnitude:.2%}",
                        "recent_weekly_avg": recent_avg,
                        "earlier_weekly_avg": earlier_avg
                    }
            
            return trends
            
        except Exception as e:
            logger.error(f"分析提交趋势失败: {e}")
            return {"error": str(e)}
    
    def _calculate_commit_quality(self, commit: GitCommit) -> float:
        """计算提交质量得分"""
        score = 0.0
        
        # 提交信息长度评分
        if len(commit.message) >= 20:
            score += 1.0
        elif len(commit.message) >= 10:
            score += 0.5
        
        # 提交类型评分
        if commit.commit_type in ['feat', 'fix', 'refactor']:
            score += 1.0
        elif commit.commit_type in ['docs', 'test']:
            score += 0.8
        elif commit.commit_type:
            score += 0.6
        
        # 文件变更合理性评分
        if 1 <= len(commit.files_changed) <= 5:
            score += 1.0
        elif len(commit.files_changed) <= 10:
            score += 0.7
        
        return score

def main():
    """主函数：命令行Git集成工具"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Git知识集成工具")
    parser.add_argument("action", choices=["sync", "report", "log", "trends"],
                      help="操作类型")
    parser.add_argument("--since", default="1 month ago", help="时间范围")
    parser.add_argument("--limit", type=int, default=100, help="提交数量限制")
    parser.add_argument("--days", type=int, default=30, help="趋势分析天数")
    
    args = parser.parse_args()
    
    integrator = GitKnowledgeIntegrator()
    
    if args.action == "sync":
        commits = integrator.get_git_log(since=args.since, limit=args.limit)
        result = integrator.sync_commits_to_neo4j(commits)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        
    elif args.action == "report":
        report = integrator.generate_development_report(since=args.since)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        
    elif args.action == "log":
        log_file = integrator.create_development_log(since=args.since)
        print(f"开发日志已创建: {log_file}")
        
    elif args.action == "trends":
        trends = integrator.analyze_commit_trends(days=args.days)
        print(json.dumps(trends, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()