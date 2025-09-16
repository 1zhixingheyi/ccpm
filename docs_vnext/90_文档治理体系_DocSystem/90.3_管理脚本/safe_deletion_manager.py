#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
安全删除管理器 - Phase 3 防遗漏框架核心组件
结合docs_vnext治理方案实现安全的文档删除管理

基于知识管理系统原则：工具应服务目标，而非相反
"""

import json
import logging
import os
import shutil
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional, Set, Tuple
import hashlib
import yaml
from dataclasses import dataclass, asdict
import sqlite3

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'safe_deletion_manager_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class DocumentSafetyProfile:
    """文档安全档案"""
    path: str
    md5_hash: str
    last_modified: str
    file_size: int
    safety_level: str  # CRITICAL, HIGH, MEDIUM, LOW
    preservation_reasons: List[str]
    coverage_data: Dict[str, float]
    dependency_count: int
    historical_value: float
    quarantine_safe: bool
    deletion_approval: bool

@dataclass
class DeletionSession:
    """删除会话记录"""
    session_id: str
    timestamp: str
    total_files: int
    approved_deletions: int
    quarantined_files: int
    preserved_files: int
    rollback_ready: bool

class SafeDeletionManager:
    """安全删除管理器"""
    
    def __init__(self, project_root: str = None):
        self.project_root = Path(project_root or os.getcwd())
        self.quarantine_dir = self.project_root / "backup" / "quarantine"
        self.metadata_db = self.project_root / "backup" / "deletion_metadata.db"
        self.safety_profiles_file = self.project_root / "backup" / "safety_profiles.json"
        self.docs_vnext_dir = self.project_root / "docs_vnext"
        self.claude_md_support_dir = self.project_root / "claude_md_支持"
        
        # 确保必需目录存在
        self.quarantine_dir.mkdir(parents=True, exist_ok=True)
        (self.project_root / "backup").mkdir(exist_ok=True)
        
        # 初始化数据库
        self._init_database()
        
        # 安全删除规则
        self.safety_rules = self._load_safety_rules()
        
        logger.info(f"安全删除管理器初始化完成，项目根目录: {self.project_root}")
        logger.info(f"隔离目录: {self.quarantine_dir}")
    
    def _init_database(self) -> None:
        """初始化元数据数据库"""
        with sqlite3.connect(self.metadata_db) as conn:
            cursor = conn.cursor()
            
            # 创建文档安全档案表
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS document_profiles (
                path TEXT PRIMARY KEY,
                md5_hash TEXT,
                last_modified TEXT,
                file_size INTEGER,
                safety_level TEXT,
                preservation_reasons TEXT,
                coverage_data TEXT,
                dependency_count INTEGER,
                historical_value REAL,
                quarantine_safe INTEGER,
                deletion_approval INTEGER,
                created_at TEXT
            )
            ''')
            
            # 创建删除会话表
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS deletion_sessions (
                session_id TEXT PRIMARY KEY,
                timestamp TEXT,
                total_files INTEGER,
                approved_deletions INTEGER,
                quarantined_files INTEGER,
                preserved_files INTEGER,
                rollback_ready INTEGER,
                status TEXT
            )
            ''')
            
            # 创建删除操作日志表
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS deletion_operations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                file_path TEXT,
                operation_type TEXT,
                timestamp TEXT,
                details TEXT,
                rollback_info TEXT
            )
            ''')
            
            conn.commit()
            logger.info("数据库初始化完成")
    
    def _load_safety_rules(self) -> Dict[str, Any]:
        """加载安全删除规则"""
        default_rules = {
            "preservation_patterns": [
                r"\.env*",
                r".*requirements.*",
                r".*package\.json",
                r".*README.*",
                r".*LICENSE.*",
                r".*\.gitignore",
                r".*Makefile",
                r".*setup\.py",
                r".*__init__\.py",
                r".*config.*\.yaml",
                r".*MODULE_REFACTOR_GUIDE.*"
            ],
            "critical_directories": [
                "L_STORAGE", "L_SERVICE", "L_GATEWAY", 
                "L_ADAPTER", "L_UI", "config", "scripts",
                "docs_vnext", "claude_md_支持"
            ],
            "coverage_thresholds": {
                "CRITICAL": 1.0,    # 必须100%覆盖
                "HIGH": 0.98,       # 必须98%以上覆盖
                "MEDIUM": 0.95,     # 必须95%以上覆盖
                "LOW": 0.90         # 必须90%以上覆盖
            },
            "quarantine_days": 30,      # 隔离期天数
            "rollback_window": 7        # 回滚窗口天数
        }
        
        rules_file = self.project_root / "backup" / "safety_rules.yaml"
        if rules_file.exists():
            try:
                with open(rules_file, 'r', encoding='utf-8') as f:
                    custom_rules = yaml.safe_load(f)
                default_rules.update(custom_rules)
                logger.info("已加载自定义安全规则")
            except Exception as e:
                logger.warning(f"加载自定义规则失败，使用默认规则: {e}")
        
        return default_rules
    
    def analyze_claude_md_support(self) -> Dict[str, Any]:
        """分析claude_md_支持目录结构和内容"""
        if not self.claude_md_support_dir.exists():
            logger.warning(f"claude_md_支持目录不存在: {self.claude_md_support_dir}")
            return {"status": "not_found", "files": []}
        
        analysis = {
            "directory": str(self.claude_md_support_dir),
            "total_files": 0,
            "file_types": {},
            "files": [],
            "total_size": 0,
            "recommendations": []
        }
        
        logger.info(f"开始分析claude_md_支持目录: {self.claude_md_support_dir}")
        
        for file_path in self.claude_md_support_dir.rglob("*"):
            if file_path.is_file():
                try:
                    stat = file_path.stat()
                    relative_path = file_path.relative_to(self.claude_md_support_dir)
                    
                    file_info = {
                        "path": str(file_path),
                        "relative_path": str(relative_path),
                        "size": stat.st_size,
                        "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                        "extension": file_path.suffix.lower(),
                        "md5": self._calculate_md5(file_path)
                    }
                    
                    analysis["files"].append(file_info)
                    analysis["total_files"] += 1
                    analysis["total_size"] += stat.st_size
                    
                    # 统计文件类型
                    ext = file_path.suffix.lower()
                    if ext in analysis["file_types"]:
                        analysis["file_types"][ext] += 1
                    else:
                        analysis["file_types"][ext] = 1
                        
                except Exception as e:
                    logger.error(f"分析文件失败 {file_path}: {e}")
        
        # 生成建议
        if analysis["total_files"] > 0:
            analysis["recommendations"].extend([
                "claude_md_支持目录包含Claude工作配置文件，建议纳入vNext治理",
                "检查是否与docs_vnext目录存在内容重复",
                "评估是否需要移动到统一的文档治理体系中",
                f"目录包含{analysis['total_files']}个文件，总大小{analysis['total_size']/1024:.2f}KB"
            ])
        
        logger.info(f"claude_md_支持目录分析完成: {analysis['total_files']}个文件")
        return analysis
    
    def create_safety_profile(self, file_path: Path, coverage_data: Dict = None) -> DocumentSafetyProfile:
        """为文档创建安全档案"""
        if not file_path.exists():
            raise FileNotFoundError(f"文档不存在: {file_path}")
        
        stat = file_path.stat()
        md5_hash = self._calculate_md5(file_path)
        
        # 评估安全级别
        safety_level = self._assess_safety_level(file_path)
        
        # 分析保留理由
        preservation_reasons = self._analyze_preservation_reasons(file_path)
        
        # 计算依赖关系数量
        dependency_count = self._count_dependencies(file_path)
        
        # 评估历史价值
        historical_value = self._assess_historical_value(file_path)
        
        # 评估隔离安全性
        quarantine_safe = self._assess_quarantine_safety(file_path)
        
        profile = DocumentSafetyProfile(
            path=str(file_path),
            md5_hash=md5_hash,
            last_modified=datetime.fromtimestamp(stat.st_mtime).isoformat(),
            file_size=stat.st_size,
            safety_level=safety_level,
            preservation_reasons=preservation_reasons,
            coverage_data=coverage_data or {},
            dependency_count=dependency_count,
            historical_value=historical_value,
            quarantine_safe=quarantine_safe,
            deletion_approval=False
        )
        
        # 保存到数据库
        self._save_safety_profile(profile)
        
        return profile
    
    def _assess_safety_level(self, file_path: Path) -> str:
        """评估文档安全级别"""
        path_str = str(file_path)
        
        # CRITICAL - 关键配置和核心文件
        critical_patterns = [
            "main.py", "app.py", "__init__.py",
            "requirements", "package.json", "setup.py",
            ".env", "Makefile", "docker",
            "MODULE_REFACTOR_GUIDE", "CLAUDE.md"
        ]
        
        for pattern in critical_patterns:
            if pattern.lower() in path_str.lower():
                return "CRITICAL"
        
        # HIGH - 重要目录和文档
        high_dirs = ["L_STORAGE", "L_SERVICE", "L_GATEWAY", "L_ADAPTER", "L_UI", 
                     "config", "scripts", "docs_vnext", "claude_md_支持"]
        
        for dir_name in high_dirs:
            if dir_name in path_str:
                return "HIGH"
        
        # MEDIUM - 文档和测试
        if any(ext in file_path.suffix.lower() for ext in ['.md', '.yaml', '.yml', '.py']):
            return "MEDIUM"
        
        # LOW - 其他文件
        return "LOW"
    
    def _analyze_preservation_reasons(self, file_path: Path) -> List[str]:
        """分析文档保留理由"""
        reasons = []
        path_str = str(file_path)
        
        # 检查保留模式
        for pattern in self.safety_rules["preservation_patterns"]:
            if pattern.replace(".*", "") in path_str:
                reasons.append(f"匹配保留模式: {pattern}")
        
        # 检查关键目录
        for critical_dir in self.safety_rules["critical_directories"]:
            if critical_dir in path_str:
                reasons.append(f"位于关键目录: {critical_dir}")
        
        # 检查文件类型
        if file_path.suffix.lower() in ['.py', '.yaml', '.yml', '.json', '.md']:
            reasons.append("重要文件类型")
        
        # 检查文件大小
        if file_path.stat().st_size < 1024:  # 小于1KB的文件通常是配置
            reasons.append("小文件可能是配置")
        
        return reasons
    
    def _count_dependencies(self, file_path: Path) -> int:
        """计算文档依赖关系数量"""
        # 简化实现，实际可以扫描import、require等
        dependency_count = 0
        
        if file_path.suffix.lower() == '.py':
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    dependency_count += content.count('import ')
                    dependency_count += content.count('from ')
            except Exception:
                pass
        
        return dependency_count
    
    def _assess_historical_value(self, file_path: Path) -> float:
        """评估文档历史价值"""
        # 基于文件年龄、修改频率等评估
        try:
            stat = file_path.stat()
            age_days = (datetime.now().timestamp() - stat.st_mtime) / (24 * 3600)
            
            # 年龄越大，历史价值越低
            age_factor = max(0.1, 1.0 - age_days / 365)
            
            # 文件大小因子
            size_factor = min(1.0, stat.st_size / 10240)  # 10KB基准
            
            return age_factor * 0.7 + size_factor * 0.3
        except Exception:
            return 0.5
    
    def _assess_quarantine_safety(self, file_path: Path) -> bool:
        """评估文档隔离安全性"""
        # 检查是否是可以安全隔离的文件
        unsafe_patterns = [
            "__pycache__", ".pyc", ".git",
            "main.py", "app.py", "requirements"
        ]
        
        path_str = str(file_path).lower()
        for pattern in unsafe_patterns:
            if pattern in path_str:
                return False
        
        return True
    
    def _calculate_md5(self, file_path: Path) -> str:
        """计算文件MD5哈希"""
        hash_md5 = hashlib.md5()
        try:
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_md5.update(chunk)
            return hash_md5.hexdigest()
        except Exception as e:
            logger.error(f"计算MD5失败 {file_path}: {e}")
            return ""
    
    def _save_safety_profile(self, profile: DocumentSafetyProfile) -> None:
        """保存安全档案到数据库"""
        with sqlite3.connect(self.metadata_db) as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
            INSERT OR REPLACE INTO document_profiles 
            (path, md5_hash, last_modified, file_size, safety_level, 
             preservation_reasons, coverage_data, dependency_count, 
             historical_value, quarantine_safe, deletion_approval, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                profile.path,
                profile.md5_hash,
                profile.last_modified,
                profile.file_size,
                profile.safety_level,
                json.dumps(profile.preservation_reasons, ensure_ascii=False),
                json.dumps(profile.coverage_data, ensure_ascii=False),
                profile.dependency_count,
                profile.historical_value,
                int(profile.quarantine_safe),
                int(profile.deletion_approval),
                datetime.now().isoformat()
            ))
            
            conn.commit()
    
    def start_deletion_session(self) -> str:
        """开始删除会话"""
        session_id = f"DEL_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        session = DeletionSession(
            session_id=session_id,
            timestamp=datetime.now().isoformat(),
            total_files=0,
            approved_deletions=0,
            quarantined_files=0,
            preserved_files=0,
            rollback_ready=True
        )
        
        # 保存到数据库
        with sqlite3.connect(self.metadata_db) as conn:
            cursor = conn.cursor()
            cursor.execute('''
            INSERT INTO deletion_sessions 
            (session_id, timestamp, total_files, approved_deletions,
             quarantined_files, preserved_files, rollback_ready, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                session.session_id,
                session.timestamp,
                session.total_files,
                session.approved_deletions,
                session.quarantined_files,
                session.preserved_files,
                int(session.rollback_ready),
                "ACTIVE"
            ))
            conn.commit()
        
        logger.info(f"删除会话开始: {session_id}")
        return session_id
    
    def approve_deletion(self, file_path: str, session_id: str) -> bool:
        """批准删除操作"""
        # 检查文档安全档案
        with sqlite3.connect(self.metadata_db) as conn:
            cursor = conn.cursor()
            cursor.execute('''
            SELECT safety_level, preservation_reasons, quarantine_safe 
            FROM document_profiles WHERE path = ?
            ''', (file_path,))
            
            result = cursor.fetchone()
            if not result:
                logger.error(f"未找到文档安全档案: {file_path}")
                return False
            
            safety_level, preservation_reasons, quarantine_safe = result
            
            # CRITICAL级别文档不允许删除
            if safety_level == "CRITICAL":
                logger.warning(f"CRITICAL级别文档不允许删除: {file_path}")
                return False
            
            # 更新批准状态
            cursor.execute('''
            UPDATE document_profiles SET deletion_approval = 1 WHERE path = ?
            ''', (file_path,))
            
            # 记录操作日志
            cursor.execute('''
            INSERT INTO deletion_operations 
            (session_id, file_path, operation_type, timestamp, details)
            VALUES (?, ?, ?, ?, ?)
            ''', (
                session_id,
                file_path,
                "APPROVE",
                datetime.now().isoformat(),
                f"批准删除，安全级别: {safety_level}"
            ))
            
            conn.commit()
        
        logger.info(f"批准删除: {file_path}")
        return True
    
    def quarantine_file(self, file_path: str, session_id: str) -> bool:
        """将文件移入隔离区"""
        source_path = Path(file_path)
        if not source_path.exists():
            logger.error(f"源文件不存在: {file_path}")
            return False
        
        # 创建隔离目录结构
        relative_path = source_path.relative_to(self.project_root)
        quarantine_path = self.quarantine_dir / session_id / relative_path
        quarantine_path.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            # 移动文件到隔离区
            shutil.move(str(source_path), str(quarantine_path))
            
            # 记录隔离操作
            rollback_info = {
                "original_path": str(source_path),
                "quarantine_path": str(quarantine_path),
                "timestamp": datetime.now().isoformat()
            }
            
            with sqlite3.connect(self.metadata_db) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                INSERT INTO deletion_operations 
                (session_id, file_path, operation_type, timestamp, details, rollback_info)
                VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    session_id,
                    file_path,
                    "QUARANTINE",
                    datetime.now().isoformat(),
                    "文件已移入隔离区",
                    json.dumps(rollback_info, ensure_ascii=False)
                ))
                conn.commit()
            
            logger.info(f"文件已隔离: {file_path} -> {quarantine_path}")
            return True
            
        except Exception as e:
            logger.error(f"隔离文件失败 {file_path}: {e}")
            return False
    
    def create_comprehensive_report(self) -> Dict[str, Any]:
        """生成综合安全删除报告"""
        report = {
            "timestamp": datetime.now().isoformat(),
            "project_root": str(self.project_root),
            "analysis_summary": {
                "total_documents": 0,
                "by_safety_level": {},
                "by_approval_status": {},
                "quarantine_ready": 0
            },
            "claude_md_support_analysis": None,
            "safety_recommendations": [],
            "deletion_sessions": [],
            "risk_assessment": {}
        }
        
        # 分析claude_md_支持目录
        report["claude_md_support_analysis"] = self.analyze_claude_md_support()
        
        # 查询数据库统计信息
        with sqlite3.connect(self.metadata_db) as conn:
            cursor = conn.cursor()
            
            # 统计文档数量
            cursor.execute('SELECT COUNT(*) FROM document_profiles')
            report["analysis_summary"]["total_documents"] = cursor.fetchone()[0]
            
            # 按安全级别统计
            cursor.execute('''
            SELECT safety_level, COUNT(*) 
            FROM document_profiles 
            GROUP BY safety_level
            ''')
            for level, count in cursor.fetchall():
                report["analysis_summary"]["by_safety_level"][level] = count
            
            # 按批准状态统计
            cursor.execute('''
            SELECT deletion_approval, COUNT(*) 
            FROM document_profiles 
            GROUP BY deletion_approval
            ''')
            for approval, count in cursor.fetchall():
                status = "approved" if approval else "pending"
                report["analysis_summary"]["by_approval_status"][status] = count
            
            # 统计隔离就绪文档
            cursor.execute('''
            SELECT COUNT(*) FROM document_profiles 
            WHERE quarantine_safe = 1
            ''')
            report["analysis_summary"]["quarantine_ready"] = cursor.fetchone()[0]
            
            # 查询删除会话
            cursor.execute('''
            SELECT session_id, timestamp, status, total_files,
                   approved_deletions, quarantined_files, preserved_files
            FROM deletion_sessions 
            ORDER BY timestamp DESC LIMIT 10
            ''')
            for row in cursor.fetchall():
                report["deletion_sessions"].append({
                    "session_id": row[0],
                    "timestamp": row[1],
                    "status": row[2],
                    "total_files": row[3],
                    "approved_deletions": row[4],
                    "quarantined_files": row[5],
                    "preserved_files": row[6]
                })
        
        # 生成安全建议
        if report["claude_md_support_analysis"]["total_files"] > 0:
            report["safety_recommendations"].extend([
                "发现claude_md_支持目录，建议与docs_vnext进行整合分析",
                "检查claude_md_支持与现有文档的重复情况",
                "评估是否需要纳入统一的文档治理体系"
            ])
        
        # 风险评估
        total_docs = report["analysis_summary"]["total_documents"]
        critical_docs = report["analysis_summary"]["by_safety_level"].get("CRITICAL", 0)
        
        if total_docs > 0:
            risk_ratio = critical_docs / total_docs
            if risk_ratio > 0.1:
                report["risk_assessment"]["level"] = "HIGH"
                report["risk_assessment"]["message"] = f"项目包含{critical_docs}个关键文档，删除操作需要极度谨慎"
            elif risk_ratio > 0.05:
                report["risk_assessment"]["level"] = "MEDIUM"
                report["risk_assessment"]["message"] = "项目包含重要文档，建议分阶段执行删除"
            else:
                report["risk_assessment"]["level"] = "LOW"
                report["risk_assessment"]["message"] = "相对安全，可以开始删除操作"
        
        # 保存报告
        report_file = self.project_root / "backup" / f"safe_deletion_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        logger.info(f"综合安全删除报告已生成: {report_file}")
        return report

def main():
    """主函数 - 演示安全删除管理器功能"""
    print("🛡️ 安全删除管理器 - 开始运行")
    
    # 初始化管理器
    manager = SafeDeletionManager()
    
    # 分析claude_md_支持目录
    print("\n📁 分析claude_md_支持目录...")
    claude_analysis = manager.analyze_claude_md_support()
    print(f"发现{claude_analysis.get('total_files', 0)}个文件")
    
    # 为关键文件创建安全档案
    print("\n🔍 创建关键文件安全档案...")
    key_files = [
        "CLAUDE.md",
        "main.py",
        "requirements.txt"
    ]
    
    for file_name in key_files:
        file_path = manager.project_root / file_name
        if file_path.exists():
            try:
                profile = manager.create_safety_profile(file_path)
                print(f"✅ {file_name}: {profile.safety_level}级别")
            except Exception as e:
                print(f"❌ {file_name}: {e}")
    
    # 分析claude_md_支持目录中的文件
    if claude_analysis.get("total_files", 0) > 0:
        print(f"\n📋 分析claude_md_支持目录中的{claude_analysis['total_files']}个文件...")
        for file_info in claude_analysis.get("files", [])[:5]:  # 分析前5个文件
            try:
                file_path = Path(file_info["path"])
                profile = manager.create_safety_profile(file_path)
                print(f"✅ {file_info['relative_path']}: {profile.safety_level}级别")
            except Exception as e:
                print(f"❌ {file_info['relative_path']}: {e}")
    
    # 生成综合报告
    print("\n📊 生成综合安全删除报告...")
    report = manager.create_comprehensive_report()
    
    print(f"""
📈 安全删除管理器报告摘要:
- 总文档数: {report['analysis_summary']['total_documents']}
- claude_md_支持文件数: {report['claude_md_support_analysis'].get('total_files', 0)}
- 隔离就绪文档: {report['analysis_summary']['quarantine_ready']}
- 风险级别: {report.get('risk_assessment', {}).get('level', 'UNKNOWN')}
""")
    
    print("✅ 安全删除管理器运行完成")

if __name__ == "__main__":
    main()