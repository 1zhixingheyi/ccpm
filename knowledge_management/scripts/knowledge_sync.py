#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: knowledge_sync.py
Author: 量化交易系统 - 知识同步专家
Created: 2025-09-11
Version: 1.0.0

Description:
    知识管理自动同步脚本，负责：
    1. 项目文件变更检测和同步到Neo4j
    2. 生成知识图谱报告
    3. Obsidian知识库维护
"""

import os
import sys
import json
import logging
import hashlib
from typing import Dict, List, Any, Optional
from pathlib import Path
from datetime import datetime, timedelta
import re
from neo4j import GraphDatabase
import ast
import markdown

# 添加项目根目录到路径
sys.path.append(str(Path(__file__).parent.parent))

from config.neo4j_config import get_neo4j_config

logger = logging.getLogger(__name__)

class KnowledgeSynchronizer:
    """知识同步器"""
    
    def __init__(self, project_root: str = None):
        """初始化"""
        self.project_root = Path(project_root or Path(__file__).parent.parent)
        
        # Neo4j连接
        config = get_neo4j_config()
        self.driver = GraphDatabase.driver(
            config.uri,
            auth=(config.user, config.password)
        )
        
        # 配置
        self.obsidian_vault = Path("E:/AI/知识库/量化交易")  # 修改为你的Obsidian库路径
        self.sync_cache_file = self.project_root / "cache" / "sync_cache.json"
        self.sync_cache = self.load_sync_cache()
        
        logger.info(f"知识同步器初始化完成，项目根路径: {self.project_root}")
    
    def close(self):
        """关闭连接"""
        if self.driver:
            self.driver.close()
    
    def load_sync_cache(self) -> Dict:
        """加载同步缓存"""
        if self.sync_cache_file.exists():
            try:
                with open(self.sync_cache_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"加载同步缓存失败: {e}")
        
        return {
            "last_sync": None,
            "file_hashes": {},
            "processed_files": []
        }
    
    def save_sync_cache(self):
        """保存同步缓存"""
        self.sync_cache_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.sync_cache_file, 'w', encoding='utf-8') as f:
            json.dump(self.sync_cache, f, indent=2, ensure_ascii=False, default=str)
    
    def get_file_hash(self, file_path: Path) -> str:
        """获取文件hash"""
        try:
            with open(file_path, 'rb') as f:
                return hashlib.md5(f.read()).hexdigest()
        except Exception as e:
            logger.warning(f"获取文件hash失败 {file_path}: {e}")
            return ""
    
    def scan_changed_files(self) -> List[Dict]:
        """扫描变更的文件"""
        changed_files = []
        
        # 扫描的文件类型和目录
        scan_patterns = [
            "**/*.py",
            "**/*.md", 
            "**/*.yaml",
            "**/*.yml",
            "**/*.json"
        ]
        
        exclude_dirs = {
            ".git", "__pycache__", ".venv", "venv", "node_modules",
            ".pytest_cache", "htmlcov", "cache", "logs"
        }
        
        for pattern in scan_patterns:
            for file_path in self.project_root.glob(pattern):
                # 检查是否在排除目录中
                if any(exclude_dir in file_path.parts for exclude_dir in exclude_dirs):
                    continue
                
                relative_path = file_path.relative_to(self.project_root)
                relative_path_str = str(relative_path).replace('\\', '/')
                
                # 计算文件hash
                current_hash = self.get_file_hash(file_path)
                if not current_hash:
                    continue
                
                # 检查是否有变更
                old_hash = self.sync_cache["file_hashes"].get(relative_path_str)
                if old_hash != current_hash:
                    file_info = {
                        "path": relative_path_str,
                        "absolute_path": str(file_path),
                        "type": self.determine_file_type(file_path),
                        "size": file_path.stat().st_size,
                        "modified_time": datetime.fromtimestamp(file_path.stat().st_mtime),
                        "hash": current_hash,
                        "is_new": old_hash is None
                    }
                    changed_files.append(file_info)
                    
                    # 更新缓存
                    self.sync_cache["file_hashes"][relative_path_str] = current_hash
        
        logger.info(f"扫描到 {len(changed_files)} 个变更文件")
        return changed_files
    
    def determine_file_type(self, file_path: Path) -> str:
        """确定文件类型"""
        suffix = file_path.suffix.lower()
        name = file_path.name.lower()
        
        if suffix == '.py':
            if 'test' in name:
                return 'test_code'
            elif any(keyword in name for keyword in ['strategy', '策略']):
                return 'strategy_code'
            elif any(keyword in name for keyword in ['config', 'setting']):
                return 'config_code'
            else:
                return 'python_code'
        elif suffix == '.md':
            if any(keyword in name for keyword in ['readme', 'doc', '文档']):
                return 'documentation'
            elif any(keyword in name for keyword in ['strategy', '策略']):
                return 'strategy_doc'
            else:
                return 'markdown_doc'
        elif suffix in ['.yaml', '.yml']:
            return 'config_file'
        elif suffix == '.json':
            return 'data_file'
        else:
            return 'unknown'
    
    def analyze_python_file(self, file_path: str) -> Dict:
        """分析Python文件"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            tree = ast.parse(content)
            
            analysis = {
                "functions": [],
                "classes": [],
                "imports": [],
                "docstring": ast.get_docstring(tree),
                "complexity": 0
            }
            
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    analysis["functions"].append({
                        "name": node.name,
                        "lineno": node.lineno,
                        "docstring": ast.get_docstring(node),
                        "args": [arg.arg for arg in node.args.args]
                    })
                elif isinstance(node, ast.ClassDef):
                    analysis["classes"].append({
                        "name": node.name,
                        "lineno": node.lineno,
                        "docstring": ast.get_docstring(node),
                        "methods": [n.name for n in node.body if isinstance(n, ast.FunctionDef)]
                    })
                elif isinstance(node, (ast.Import, ast.ImportFrom)):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            analysis["imports"].append(alias.name)
                    else:
                        module = node.module or ""
                        for alias in node.names:
                            analysis["imports"].append(f"{module}.{alias.name}")
            
            analysis["complexity"] = len(analysis["functions"]) + len(analysis["classes"])
            return analysis
            
        except Exception as e:
            logger.warning(f"分析Python文件失败 {file_path}: {e}")
            return {}
    
    def analyze_markdown_file(self, file_path: str) -> Dict:
        """分析Markdown文件"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 提取标题
            headers = re.findall(r'^#+\s+(.+)$', content, re.MULTILINE)
            
            # 提取链接
            links = re.findall(r'\[([^\]]+)\]\(([^)]+)\)', content)
            
            # 提取代码块
            code_blocks = re.findall(r'```(\w+)?\n(.*?)\n```', content, re.DOTALL)
            
            # 统计信息
            analysis = {
                "title": headers[0] if headers else Path(file_path).stem,
                "headers": headers,
                "links": [{"text": link[0], "url": link[1]} for link in links],
                "code_blocks": [{"language": cb[0], "content": cb[1][:100]} for cb in code_blocks],
                "word_count": len(content.split()),
                "line_count": len(content.split('\n'))
            }
            
            return analysis
            
        except Exception as e:
            logger.warning(f"分析Markdown文件失败 {file_path}: {e}")
            return {}
    
    def sync_file_to_neo4j(self, file_info: Dict):
        """同步文件到Neo4j"""
        try:
            with self.driver.session() as session:
                # 基础文件信息
                file_data = {
                    "path": file_info["path"],
                    "type": file_info["type"],
                    "size": file_info["size"],
                    "modified_time": file_info["modified_time"],
                    "hash": file_info["hash"],
                    "is_new": file_info["is_new"]
                }
                
                # 创建或更新文件节点
                if file_info["is_new"]:
                    query = """
                        CREATE (f:File {
                            path: $path,
                            type: $type,
                            size: $size,
                            modified_time: $modified_time,
                            hash: $hash,
                            created_time: datetime(),
                            status: 'active'
                        })
                        RETURN f
                    """
                else:
                    query = """
                        MATCH (f:File {path: $path})
                        SET f.modified_time = $modified_time,
                            f.hash = $hash,
                            f.size = $size,
                            f.last_updated = datetime()
                        RETURN f
                    """
                
                result = session.run(query, file_data)
                
                # 根据文件类型进行特殊处理
                if file_info["type"] == "python_code":
                    self.sync_python_code_details(session, file_info)
                elif file_info["type"] == "strategy_code":
                    self.sync_strategy_code_details(session, file_info)
                elif file_info["type"] in ["documentation", "strategy_doc", "markdown_doc"]:
                    self.sync_markdown_details(session, file_info)
                
                logger.info(f"同步文件到Neo4j: {file_info['path']}")
                
        except Exception as e:
            logger.error(f"同步文件失败 {file_info['path']}: {e}")
    
    def sync_python_code_details(self, session, file_info: Dict):
        """同步Python代码详细信息"""
        analysis = self.analyze_python_file(file_info["absolute_path"])
        if not analysis:
            return
        
        # 创建代码节点
        session.run("""
            MATCH (f:File {path: $path})
            MERGE (f)-[:HAS_CODE]->(c:Code {
                file_path: $path,
                language: 'python',
                functions_count: $functions_count,
                classes_count: $classes_count,
                complexity: $complexity,
                docstring: $docstring
            })
        """, {
            "path": file_info["path"],
            "functions_count": len(analysis.get("functions", [])),
            "classes_count": len(analysis.get("classes", [])),
            "complexity": analysis.get("complexity", 0),
            "docstring": analysis.get("docstring", "")
        })
        
        # 创建函数节点
        for func in analysis.get("functions", []):
            session.run("""
                MATCH (c:Code {file_path: $path})
                MERGE (c)-[:DEFINES]->(func:Function {
                    name: $name,
                    file_path: $path,
                    line_number: $lineno,
                    docstring: $docstring,
                    arguments: $args
                })
            """, {
                "path": file_info["path"],
                "name": func["name"],
                "lineno": func["lineno"],
                "docstring": func.get("docstring", ""),
                "args": func.get("args", [])
            })
        
        # 创建类节点
        for cls in analysis.get("classes", []):
            session.run("""
                MATCH (c:Code {file_path: $path})
                MERGE (c)-[:DEFINES]->(class:Class {
                    name: $name,
                    file_path: $path,
                    line_number: $lineno,
                    docstring: $docstring,
                    methods: $methods
                })
            """, {
                "path": file_info["path"],
                "name": cls["name"],
                "lineno": cls["lineno"],
                "docstring": cls.get("docstring", ""),
                "methods": cls.get("methods", [])
            })
    
    def sync_strategy_code_details(self, session, file_info: Dict):
        """同步策略代码详细信息"""
        self.sync_python_code_details(session, file_info)
        
        # 尝试识别是否为已知策略
        file_name = Path(file_info["path"]).stem
        session.run("""
            MATCH (s:Strategy)
            WHERE toLower(s.name) CONTAINS toLower($name) OR toLower($name) CONTAINS toLower(s.name)
            MATCH (f:File {path: $path})
            MERGE (s)-[:IMPLEMENTED_BY]->(f)
        """, {
            "name": file_name,
            "path": file_info["path"]
        })
    
    def sync_markdown_details(self, session, file_info: Dict):
        """同步Markdown文档详细信息"""
        analysis = self.analyze_markdown_file(file_info["absolute_path"])
        if not analysis:
            return
        
        # 创建或更新文档节点
        session.run("""
            MATCH (f:File {path: $path})
            MERGE (f)-[:HAS_DOCUMENT]->(doc:Document {
                path: $path,
                title: $title,
                type: $type,
                word_count: $word_count,
                line_count: $line_count,
                headers: $headers
            })
        """, {
            "path": file_info["path"],
            "title": analysis.get("title", ""),
            "type": file_info["type"],
            "word_count": analysis.get("word_count", 0),
            "line_count": analysis.get("line_count", 0),
            "headers": analysis.get("headers", [])
        })
    
    def generate_knowledge_report(self) -> Dict:
        """生成知识图谱报告"""
        with self.driver.session() as session:
            report = {}
            
            # 统计各类节点数量
            stats_queries = [
                ("总文件数", "MATCH (f:File) RETURN count(f) as count"),
                ("Python文件数", "MATCH (f:File {type: 'python_code'}) RETURN count(f) as count"),
                ("文档文件数", "MATCH (f:File) WHERE f.type ENDS WITH 'doc' RETURN count(f) as count"),
                ("策略数量", "MATCH (s:Strategy) RETURN count(s) as count"),
                ("数据源数量", "MATCH (ds:DataSource) RETURN count(ds) as count"),
                ("模块数量", "MATCH (m:Module) RETURN count(m) as count"),
                ("函数数量", "MATCH (func:Function) RETURN count(func) as count"),
                ("类数量", "MATCH (class:Class) RETURN count(class) as count")
            ]
            
            for name, query in stats_queries:
                result = session.run(query)
                count = result.single()["count"]
                report[name] = count
            
            # 最近修改的文件
            recent_files = session.run("""
                MATCH (f:File) 
                WHERE f.modified_time > datetime() - duration('P7D')
                RETURN f.path, f.modified_time, f.type
                ORDER BY f.modified_time DESC LIMIT 10
            """).values()
            
            report["最近7天修改文件"] = [
                {
                    "path": record[0],
                    "modified_time": record[1].strftime("%Y-%m-%d %H:%M:%S"),
                    "type": record[2]
                }
                for record in recent_files
            ]
            
            # 策略开发状态
            strategy_status = session.run("""
                MATCH (s:Strategy)
                RETURN s.status, count(s) as count
                ORDER BY count DESC
            """).values()
            
            report["策略开发状态"] = {record[0]: record[1] for record in strategy_status}
            
            return report
    
    def generate_obsidian_reports(self):
        """生成Obsidian报告"""
        if not self.obsidian_vault.exists():
            logger.warning(f"Obsidian库路径不存在: {self.obsidian_vault}")
            return
        
        # 确保报告目录存在
        reports_dir = self.obsidian_vault / "reports"
        reports_dir.mkdir(parents=True, exist_ok=True)
        
        # 生成知识图谱统计报告
        report = self.generate_knowledge_report()
        report_date = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        report_content = f"""# 知识图谱统计报告
生成时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

## 📊 节点统计
"""
        
        for key, value in report.items():
            if isinstance(value, (int, float)):
                report_content += f"- **{key}**: {value}\n"
        
        report_content += f"""
## 📁 最近修改文件
"""
        
        for file_info in report.get("最近7天修改文件", []):
            report_content += f"- `{file_info['path']}` ({file_info['type']}) - {file_info['modified_time']}\n"
        
        report_content += f"""
## 🎯 策略开发状态
"""
        
        for status, count in report.get("策略开发状态", {}).items():
            report_content += f"- **{status}**: {count}个策略\n"
        
        # 保存报告
        report_file = reports_dir / f"knowledge_report_{report_date}.md"
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report_content)
        
        logger.info(f"生成Obsidian报告: {report_file}")
    
    def sync_all(self):
        """执行完整同步"""
        try:
            logger.info("开始知识同步...")
            
            # 1. 扫描变更文件
            changed_files = self.scan_changed_files()
            
            if not changed_files:
                logger.info("没有发现文件变更")
                return
            
            # 2. 同步到Neo4j
            for file_info in changed_files:
                self.sync_file_to_neo4j(file_info)
            
            # 3. 生成报告
            self.generate_obsidian_reports()
            
            # 4. 更新缓存
            self.sync_cache["last_sync"] = datetime.now()
            self.sync_cache["processed_files"].extend([f["path"] for f in changed_files])
            self.save_sync_cache()
            
            logger.info(f"✅ 知识同步完成，处理了 {len(changed_files)} 个文件")
            
        except Exception as e:
            logger.error(f"❌ 知识同步失败: {e}")
            raise

def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="知识管理同步工具")
    parser.add_argument("--project-root", help="项目根目录路径")
    parser.add_argument("--report-only", action="store_true", help="仅生成报告")
    parser.add_argument("--force-scan", action="store_true", help="强制扫描所有文件")
    
    args = parser.parse_args()
    
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    synchronizer = None
    try:
        # 创建同步器
        synchronizer = KnowledgeSynchronizer(args.project_root)
        
        if args.force_scan:
            # 清空缓存强制扫描
            synchronizer.sync_cache["file_hashes"] = {}
        
        if args.report_only:
            # 仅生成报告
            synchronizer.generate_obsidian_reports()
        else:
            # 执行完整同步
            synchronizer.sync_all()
            
    except Exception as e:
        logger.error(f"执行失败: {e}")
        sys.exit(1)
    finally:
        if synchronizer:
            synchronizer.close()

if __name__ == "__main__":
    main()