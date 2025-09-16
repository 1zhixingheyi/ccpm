#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
持续监控系统 - Phase 4 防遗漏框架 + 自查自检机制
实时监控文档整理系统的健康状态，及时发现和修复问题

设计理念：
1. 实时健康监控 - 持续检查系统各组件状态
2. 自查自检机制 - 主动发现潜在问题
3. 自动修复能力 - 对轻微问题进行自动修复
4. 预警通知系统 - 及时通知严重问题
5. 持续改进机制 - 通过问题模式识别不断完善系统
"""

import json
import logging
import os
import time
import threading
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional, Set, Tuple
import sqlite3
import hashlib
import yaml
from dataclasses import dataclass, asdict
import shutil

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'monitoring_system_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class SystemHealthMetric:
    """系统健康指标"""
    component: str
    status: str  # HEALTHY, WARNING, CRITICAL, DOWN
    last_check: str
    metrics: Dict[str, Any]
    issues: List[str]
    auto_fixes: List[str]

@dataclass
class SelfCheckResult:
    """自查结果"""
    check_type: str
    passed: bool
    issues_found: List[str]
    recommendations: List[str]
    auto_fixed: bool
    details: Dict[str, Any]

class ContinuousMonitoringSystem:
    """持续监控系统"""
    
    def __init__(self, project_root: str = None):
        self.project_root = Path(project_root or os.getcwd())
        self.monitoring_db = self.project_root / "backup" / "monitoring.db"
        self.health_report_dir = self.project_root / "backup" / "health_reports"
        self.docs_vnext_dir = self.project_root / "docs_vnext"
        self.claude_md_support_dir = self.project_root / "claude_md_支持"
        
        # 确保目录存在
        self.health_report_dir.mkdir(parents=True, exist_ok=True)
        
        # 监控配置
        self.monitoring_config = self._load_monitoring_config()
        
        # 初始化数据库
        self._init_monitoring_db()
        
        # 监控状态
        self.monitoring_active = False
        self.monitoring_thread = None
        
        logger.info(f"持续监控系统初始化完成，项目根目录: {self.project_root}")
    
    def _load_monitoring_config(self) -> Dict[str, Any]:
        """加载监控配置"""
        default_config = {
            "check_intervals": {
                "system_health": 300,      # 5分钟
                "file_integrity": 600,     # 10分钟
                "storage_usage": 1800,     # 30分钟
                "process_health": 60,      # 1分钟
                "self_check": 3600         # 1小时
            },
            "thresholds": {
                "disk_usage_warning": 80,
                "disk_usage_critical": 95,
                "file_count_change": 50,
                "response_time_warning": 5.0,
                "response_time_critical": 15.0
            },
            "auto_fix_enabled": True,
            "notification_enabled": True,
            "components_to_monitor": [
                "docs_vnext_structure",
                "claude_md_support",
                "backup_system",
                "database_health",
                "script_integrity",
                "file_permissions"
            ]
        }
        
        config_file = self.project_root / "backup" / "monitoring_config.yaml"
        if config_file.exists():
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    custom_config = yaml.safe_load(f)
                default_config.update(custom_config)
                logger.info("已加载自定义监控配置")
            except Exception as e:
                logger.warning(f"加载监控配置失败，使用默认配置: {e}")
        
        return default_config
    
    def _init_monitoring_db(self) -> None:
        """初始化监控数据库"""
        with sqlite3.connect(self.monitoring_db) as conn:
            cursor = conn.cursor()
            
            # 系统健康指标表
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS health_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                component TEXT,
                status TEXT,
                timestamp TEXT,
                metrics TEXT,
                issues TEXT,
                auto_fixes TEXT
            )
            ''')
            
            # 自查记录表
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS self_check_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                check_type TEXT,
                timestamp TEXT,
                passed INTEGER,
                issues_found TEXT,
                recommendations TEXT,
                auto_fixed INTEGER,
                details TEXT
            )
            ''')
            
            # 问题趋势表
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS issue_patterns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pattern_type TEXT,
                pattern_description TEXT,
                occurrence_count INTEGER,
                first_seen TEXT,
                last_seen TEXT,
                resolution_strategy TEXT
            )
            ''')
            
            # 性能基线表
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS performance_baselines (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                metric_name TEXT,
                baseline_value REAL,
                current_value REAL,
                threshold_warning REAL,
                threshold_critical REAL,
                last_updated TEXT
            )
            ''')
            
            conn.commit()
            logger.info("监控数据库初始化完成")
    
    def start_monitoring(self) -> bool:
        """启动持续监控"""
        if self.monitoring_active:
            logger.warning("监控系统已在运行")
            return False
        
        self.monitoring_active = True
        self.monitoring_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self.monitoring_thread.start()
        
        logger.info("持续监控系统已启动")
        return True
    
    def stop_monitoring(self) -> bool:
        """停止持续监控"""
        if not self.monitoring_active:
            logger.warning("监控系统未运行")
            return False
        
        self.monitoring_active = False
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=10)
        
        logger.info("持续监控系统已停止")
        return True
    
    def _monitoring_loop(self) -> None:
        """监控主循环"""
        last_checks = {}
        
        while self.monitoring_active:
            try:
                current_time = datetime.now()
                
                # 检查各个组件
                for component in self.monitoring_config["components_to_monitor"]:
                    interval = self.monitoring_config["check_intervals"].get("system_health", 300)
                    
                    if (component not in last_checks or 
                        (current_time - last_checks[component]).total_seconds() >= interval):
                        
                        self._check_component_health(component)
                        last_checks[component] = current_time
                
                # 执行自查
                if ("self_check" not in last_checks or 
                    (current_time - last_checks["self_check"]).total_seconds() >= 
                    self.monitoring_config["check_intervals"]["self_check"]):
                    
                    self.perform_comprehensive_self_check()
                    last_checks["self_check"] = current_time
                
                # 休眠一段时间
                time.sleep(30)  # 30秒检查一次
                
            except Exception as e:
                logger.error(f"监控循环出错: {e}")
                time.sleep(60)  # 出错时等待1分钟
    
    def _check_component_health(self, component: str) -> SystemHealthMetric:
        """检查组件健康状态"""
        metric = SystemHealthMetric(
            component=component,
            status="HEALTHY",
            last_check=datetime.now().isoformat(),
            metrics={},
            issues=[],
            auto_fixes=[]
        )
        
        try:
            if component == "docs_vnext_structure":
                metric = self._check_docs_vnext_health()
            elif component == "claude_md_support":
                metric = self._check_claude_md_support_health()
            elif component == "backup_system":
                metric = self._check_backup_system_health()
            elif component == "database_health":
                metric = self._check_database_health()
            elif component == "script_integrity":
                metric = self._check_script_integrity()
            elif component == "file_permissions":
                metric = self._check_file_permissions()
            
            # 保存健康指标
            self._save_health_metric(metric)
            
            # 自动修复轻微问题
            if metric.issues and self.monitoring_config.get("auto_fix_enabled", True):
                self._attempt_auto_fixes(metric)
            
        except Exception as e:
            metric.status = "CRITICAL"
            metric.issues.append(f"检查组件时出错: {str(e)}")
            logger.error(f"检查组件健康状态失败 {component}: {e}")
        
        return metric
    
    def _check_docs_vnext_health(self) -> SystemHealthMetric:
        """检查docs_vnext结构健康状态"""
        metric = SystemHealthMetric(
            component="docs_vnext_structure",
            status="HEALTHY",
            last_check=datetime.now().isoformat(),
            metrics={},
            issues=[],
            auto_fixes=[]
        )
        
        if not self.docs_vnext_dir.exists():
            metric.status = "CRITICAL"
            metric.issues.append("docs_vnext目录不存在")
            return metric
        
        # 检查核心文件
        core_files = [
            "导航.yaml",
            "LOCKS.yaml",
            "02_规划/vNext_文档治理实施方案_v1.0.yaml"
        ]
        
        missing_files = []
        for file_path in core_files:
            full_path = self.docs_vnext_dir / file_path
            if not full_path.exists():
                missing_files.append(file_path)
        
        if missing_files:
            metric.status = "WARNING"
            metric.issues.append(f"缺少核心文件: {', '.join(missing_files)}")
        
        # 检查文件数量变化
        try:
            file_count = len(list(self.docs_vnext_dir.rglob("*")))
            metric.metrics["file_count"] = file_count
            
            # 与历史基线比较
            baseline = self._get_performance_baseline("docs_vnext_file_count")
            if baseline and abs(file_count - baseline) > 10:
                metric.status = "WARNING"
                metric.issues.append(f"文件数量异常变化: {file_count} vs 基线 {baseline}")
        
        except Exception as e:
            metric.issues.append(f"统计文件数量失败: {str(e)}")
        
        return metric
    
    def _check_claude_md_support_health(self) -> SystemHealthMetric:
        """检查claude_md_支持目录健康状态"""
        metric = SystemHealthMetric(
            component="claude_md_support",
            status="HEALTHY",
            last_check=datetime.now().isoformat(),
            metrics={},
            issues=[],
            auto_fixes=[]
        )
        
        if not self.claude_md_support_dir.exists():
            metric.status = "WARNING"
            metric.issues.append("claude_md_支持目录不存在，这可能是正常的")
            return metric
        
        # 统计文件信息
        try:
            files = list(self.claude_md_support_dir.rglob("*"))
            file_count = len([f for f in files if f.is_file()])
            total_size = sum(f.stat().st_size for f in files if f.is_file())
            
            metric.metrics.update({
                "file_count": file_count,
                "total_size_kb": total_size / 1024,
                "last_modified": max(f.stat().st_mtime for f in files if f.is_file()) if file_count > 0 else 0
            })
            
            # 检查是否有与docs_vnext重复的文件
            if file_count > 0:
                # 这里可以添加重复检查逻辑
                pass
                
        except Exception as e:
            metric.issues.append(f"分析claude_md_支持目录失败: {str(e)}")
        
        return metric
    
    def _check_backup_system_health(self) -> SystemHealthMetric:
        """检查备份系统健康状态"""
        metric = SystemHealthMetric(
            component="backup_system",
            status="HEALTHY",
            last_check=datetime.now().isoformat(),
            metrics={},
            issues=[],
            auto_fixes=[]
        )
        
        backup_dir = self.project_root / "backup"
        
        if not backup_dir.exists():
            metric.status = "CRITICAL"
            metric.issues.append("备份目录不存在")
            if self.monitoring_config.get("auto_fix_enabled", True):
                backup_dir.mkdir(parents=True, exist_ok=True)
                metric.auto_fixes.append("自动创建备份目录")
                metric.status = "WARNING"
            return metric
        
        # 检查磁盘空间
        try:
            import shutil
            total, used, free = shutil.disk_usage(backup_dir)
            usage_percent = (used / total) * 100
            
            metric.metrics.update({
                "disk_total_gb": total / (1024**3),
                "disk_used_gb": used / (1024**3),
                "disk_free_gb": free / (1024**3),
                "disk_usage_percent": usage_percent
            })
            
            warning_threshold = self.monitoring_config["thresholds"]["disk_usage_warning"]
            critical_threshold = self.monitoring_config["thresholds"]["disk_usage_critical"]
            
            if usage_percent >= critical_threshold:
                metric.status = "CRITICAL"
                metric.issues.append(f"磁盘空间严重不足: {usage_percent:.1f}%")
            elif usage_percent >= warning_threshold:
                metric.status = "WARNING"
                metric.issues.append(f"磁盘空间不足: {usage_percent:.1f}%")
        
        except Exception as e:
            metric.issues.append(f"检查磁盘空间失败: {str(e)}")
        
        return metric
    
    def _check_database_health(self) -> SystemHealthMetric:
        """检查数据库健康状态"""
        metric = SystemHealthMetric(
            component="database_health",
            status="HEALTHY",
            last_check=datetime.now().isoformat(),
            metrics={},
            issues=[],
            auto_fixes=[]
        )
        
        db_files = [
            self.project_root / "backup" / "monitoring.db",
            self.project_root / "backup" / "deletion_metadata.db"
        ]
        
        for db_file in db_files:
            try:
                if db_file.exists():
                    # 测试数据库连接
                    with sqlite3.connect(db_file, timeout=5.0) as conn:
                        cursor = conn.cursor()
                        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                        tables = cursor.fetchall()
                        
                        db_size = db_file.stat().st_size / 1024  # KB
                        metric.metrics[f"{db_file.name}_size_kb"] = db_size
                        metric.metrics[f"{db_file.name}_tables"] = len(tables)
                else:
                    metric.status = "WARNING"
                    metric.issues.append(f"数据库文件不存在: {db_file.name}")
                    
            except Exception as e:
                metric.status = "CRITICAL"
                metric.issues.append(f"数据库连接失败 {db_file.name}: {str(e)}")
        
        return metric
    
    def _check_script_integrity(self) -> SystemHealthMetric:
        """检查脚本完整性"""
        metric = SystemHealthMetric(
            component="script_integrity",
            status="HEALTHY",
            last_check=datetime.now().isoformat(),
            metrics={},
            issues=[],
            auto_fixes=[]
        )
        
        scripts_dir = self.project_root / "scripts"
        if not scripts_dir.exists():
            metric.status = "WARNING"
            metric.issues.append("scripts目录不存在")
            return metric
        
        # 检查关键脚本
        critical_scripts = [
            "pre_consolidation_analysis.py",
            "enhanced_docs_inventory.py",
            "intelligent_coverage_analyzer.py",
            "safe_deletion_manager.py",
            "continuous_monitoring_system.py"
        ]
        
        missing_scripts = []
        corrupted_scripts = []
        
        for script_name in critical_scripts:
            script_path = scripts_dir / script_name
            if not script_path.exists():
                missing_scripts.append(script_name)
            else:
                # 检查脚本完整性（简单的语法检查）
                try:
                    with open(script_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        
                    # 基本完整性检查
                    if len(content) < 100:  # 太短可能有问题
                        corrupted_scripts.append(f"{script_name} (内容过短)")
                    elif not content.strip().startswith(('#!/usr/bin/env python', '# -*- coding: utf-8 -*-')):
                        corrupted_scripts.append(f"{script_name} (缺少文件头)")
                        
                except Exception as e:
                    corrupted_scripts.append(f"{script_name} (读取失败: {str(e)})")
        
        if missing_scripts:
            metric.status = "CRITICAL"
            metric.issues.append(f"缺少关键脚本: {', '.join(missing_scripts)}")
        
        if corrupted_scripts:
            metric.status = "WARNING"
            metric.issues.append(f"脚本可能损坏: {', '.join(corrupted_scripts)}")
        
        metric.metrics["total_scripts"] = len(list(scripts_dir.glob("*.py")))
        
        return metric
    
    def _check_file_permissions(self) -> SystemHealthMetric:
        """检查文件权限"""
        metric = SystemHealthMetric(
            component="file_permissions",
            status="HEALTHY",
            last_check=datetime.now().isoformat(),
            metrics={},
            issues=[],
            auto_fixes=[]
        )
        
        # 检查关键目录的访问权限
        critical_paths = [
            self.project_root,
            self.project_root / "backup",
            self.project_root / "scripts",
            self.docs_vnext_dir
        ]
        
        permission_issues = []
        
        for path in critical_paths:
            if path.exists():
                try:
                    # 测试读写权限
                    test_file = path / f".permission_test_{datetime.now().timestamp()}"
                    test_file.write_text("test")
                    test_file.unlink()
                except Exception as e:
                    permission_issues.append(f"{path.name}: {str(e)}")
        
        if permission_issues:
            metric.status = "WARNING"
            metric.issues.extend([f"权限问题: {issue}" for issue in permission_issues])
        
        return metric
    
    def _save_health_metric(self, metric: SystemHealthMetric) -> None:
        """保存健康指标到数据库"""
        with sqlite3.connect(self.monitoring_db) as conn:
            cursor = conn.cursor()
            cursor.execute('''
            INSERT INTO health_metrics 
            (component, status, timestamp, metrics, issues, auto_fixes)
            VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                metric.component,
                metric.status,
                metric.last_check,
                json.dumps(metric.metrics, ensure_ascii=False),
                json.dumps(metric.issues, ensure_ascii=False),
                json.dumps(metric.auto_fixes, ensure_ascii=False)
            ))
            conn.commit()
    
    def _attempt_auto_fixes(self, metric: SystemHealthMetric) -> None:
        """尝试自动修复问题"""
        for issue in metric.issues:
            try:
                if "目录不存在" in issue and "备份" in issue:
                    (self.project_root / "backup").mkdir(parents=True, exist_ok=True)
                    metric.auto_fixes.append(f"自动创建备份目录")
                elif "权限" in issue:
                    # 这里可以添加权限修复逻辑
                    pass
                    
            except Exception as e:
                logger.error(f"自动修复失败 {issue}: {e}")
    
    def _get_performance_baseline(self, metric_name: str) -> Optional[float]:
        """获取性能基线"""
        try:
            with sqlite3.connect(self.monitoring_db) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                SELECT baseline_value FROM performance_baselines 
                WHERE metric_name = ? ORDER BY last_updated DESC LIMIT 1
                ''', (metric_name,))
                result = cursor.fetchone()
                return result[0] if result else None
        except Exception:
            return None
    
    def perform_comprehensive_self_check(self) -> List[SelfCheckResult]:
        """执行综合自查"""
        logger.info("开始执行综合自查...")
        
        results = []
        
        # 检查项目列表
        checks = [
            ("structure_integrity", self._check_structure_integrity),
            ("data_consistency", self._check_data_consistency),
            ("process_health", self._check_process_health),
            ("performance_regression", self._check_performance_regression),
            ("security_compliance", self._check_security_compliance)
        ]
        
        for check_name, check_func in checks:
            try:
                result = check_func()
                results.append(result)
                self._save_self_check_result(result)
            except Exception as e:
                error_result = SelfCheckResult(
                    check_type=check_name,
                    passed=False,
                    issues_found=[f"自查执行失败: {str(e)}"],
                    recommendations=[f"修复{check_name}自查功能"],
                    auto_fixed=False,
                    details={"error": str(e)}
                )
                results.append(error_result)
                self._save_self_check_result(error_result)
        
        # 生成自查报告
        self._generate_self_check_report(results)
        
        logger.info(f"综合自查完成，检查了{len(results)}个项目")
        return results
    
    def _check_structure_integrity(self) -> SelfCheckResult:
        """检查结构完整性"""
        issues = []
        recommendations = []
        auto_fixed = False
        
        # 检查关键目录结构
        required_dirs = [
            "backup",
            "scripts", 
            "docs_vnext"
        ]
        
        for dir_name in required_dirs:
            dir_path = self.project_root / dir_name
            if not dir_path.exists():
                issues.append(f"缺少必需目录: {dir_name}")
                if self.monitoring_config.get("auto_fix_enabled", True):
                    try:
                        dir_path.mkdir(parents=True, exist_ok=True)
                        recommendations.append(f"自动创建了目录: {dir_name}")
                        auto_fixed = True
                    except Exception as e:
                        recommendations.append(f"手动创建目录: {dir_name}")
                else:
                    recommendations.append(f"手动创建目录: {dir_name}")
        
        return SelfCheckResult(
            check_type="structure_integrity",
            passed=len(issues) == 0,
            issues_found=issues,
            recommendations=recommendations,
            auto_fixed=auto_fixed,
            details={"checked_dirs": required_dirs}
        )
    
    def _check_data_consistency(self) -> SelfCheckResult:
        """检查数据一致性"""
        issues = []
        recommendations = []
        
        # 检查数据库一致性
        try:
            with sqlite3.connect(self.monitoring_db) as conn:
                cursor = conn.cursor()
                
                # 检查表是否存在
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                tables = [row[0] for row in cursor.fetchall()]
                
                required_tables = ["health_metrics", "self_check_results", "issue_patterns"]
                missing_tables = [table for table in required_tables if table not in tables]
                
                if missing_tables:
                    issues.append(f"数据库缺少表: {', '.join(missing_tables)}")
                    recommendations.append("重新初始化数据库")
        
        except Exception as e:
            issues.append(f"数据库连接失败: {str(e)}")
            recommendations.append("检查数据库文件权限和完整性")
        
        return SelfCheckResult(
            check_type="data_consistency",
            passed=len(issues) == 0,
            issues_found=issues,
            recommendations=recommendations,
            auto_fixed=False,
            details={}
        )
    
    def _check_process_health(self) -> SelfCheckResult:
        """检查进程健康状态"""
        issues = []
        recommendations = []
        
        # 检查监控状态
        if not self.monitoring_active:
            issues.append("监控系统未运行")
            recommendations.append("启动监控系统")
        
        # 检查内存使用
        try:
            import psutil
            process = psutil.Process()
            memory_mb = process.memory_info().rss / 1024 / 1024
            
            if memory_mb > 500:  # 超过500MB
                issues.append(f"内存使用过高: {memory_mb:.1f}MB")
                recommendations.append("考虑重启监控系统")
        except ImportError:
            # psutil 不可用，跳过内存检查
            pass
        except Exception as e:
            issues.append(f"检查进程状态失败: {str(e)}")
        
        return SelfCheckResult(
            check_type="process_health",
            passed=len(issues) == 0,
            issues_found=issues,
            recommendations=recommendations,
            auto_fixed=False,
            details={}
        )
    
    def _check_performance_regression(self) -> SelfCheckResult:
        """检查性能回归"""
        issues = []
        recommendations = []
        
        # 这里可以添加性能检查逻辑
        # 比如检查响应时间、吞吐量等
        
        return SelfCheckResult(
            check_type="performance_regression",
            passed=True,
            issues_found=issues,
            recommendations=recommendations,
            auto_fixed=False,
            details={}
        )
    
    def _check_security_compliance(self) -> SelfCheckResult:
        """检查安全合规性"""
        issues = []
        recommendations = []
        
        # 检查敏感文件权限
        sensitive_files = [
            self.monitoring_db,
            self.project_root / "backup" / "deletion_metadata.db"
        ]
        
        for file_path in sensitive_files:
            if file_path.exists():
                try:
                    # 检查文件权限（简化版）
                    stat = file_path.stat()
                    # 在实际实现中可以添加更详细的权限检查
                except Exception as e:
                    issues.append(f"无法检查文件权限: {file_path.name}")
        
        return SelfCheckResult(
            check_type="security_compliance",
            passed=len(issues) == 0,
            issues_found=issues,
            recommendations=recommendations,
            auto_fixed=False,
            details={}
        )
    
    def _save_self_check_result(self, result: SelfCheckResult) -> None:
        """保存自查结果"""
        with sqlite3.connect(self.monitoring_db) as conn:
            cursor = conn.cursor()
            cursor.execute('''
            INSERT INTO self_check_results 
            (check_type, timestamp, passed, issues_found, recommendations, auto_fixed, details)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                result.check_type,
                datetime.now().isoformat(),
                int(result.passed),
                json.dumps(result.issues_found, ensure_ascii=False),
                json.dumps(result.recommendations, ensure_ascii=False),
                int(result.auto_fixed),
                json.dumps(result.details, ensure_ascii=False)
            ))
            conn.commit()
    
    def _generate_self_check_report(self, results: List[SelfCheckResult]) -> None:
        """生成自查报告"""
        report = {
            "timestamp": datetime.now().isoformat(),
            "total_checks": len(results),
            "passed_checks": sum(1 for r in results if r.passed),
            "failed_checks": sum(1 for r in results if not r.passed),
            "auto_fixes_applied": sum(1 for r in results if r.auto_fixed),
            "results": [asdict(r) for r in results]
        }
        
        report_file = self.health_report_dir / f"self_check_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        logger.info(f"自查报告已生成: {report_file}")
    
    def generate_system_status_report(self) -> Dict[str, Any]:
        """生成系统状态报告"""
        report = {
            "timestamp": datetime.now().isoformat(),
            "monitoring_status": "ACTIVE" if self.monitoring_active else "INACTIVE",
            "system_health": {},
            "recent_issues": [],
            "performance_trends": {},
            "recommendations": []
        }
        
        # 查询最近的健康指标
        with sqlite3.connect(self.monitoring_db) as conn:
            cursor = conn.cursor()
            
            # 最新健康状态
            cursor.execute('''
            SELECT component, status, timestamp, issues 
            FROM health_metrics 
            WHERE timestamp > datetime('now', '-1 hour')
            ORDER BY timestamp DESC
            ''')
            
            for row in cursor.fetchall():
                component, status, timestamp, issues = row
                issues_list = json.loads(issues) if issues else []
                
                report["system_health"][component] = {
                    "status": status,
                    "last_check": timestamp,
                    "issues": issues_list
                }
                
                if status in ["WARNING", "CRITICAL"]:
                    report["recent_issues"].extend(issues_list)
        
        # 生成建议
        critical_components = [comp for comp, data in report["system_health"].items() 
                             if data["status"] == "CRITICAL"]
        if critical_components:
            report["recommendations"].append(f"立即处理CRITICAL状态组件: {', '.join(critical_components)}")
        
        warning_components = [comp for comp, data in report["system_health"].items() 
                            if data["status"] == "WARNING"]
        if warning_components:
            report["recommendations"].append(f"关注WARNING状态组件: {', '.join(warning_components)}")
        
        return report

def main():
    """主函数 - 演示监控系统功能"""
    print("🔍 持续监控系统 - 开始运行")
    
    # 初始化监控系统
    monitor = ContinuousMonitoringSystem()
    
    print("\n📊 执行综合自查...")
    self_check_results = monitor.perform_comprehensive_self_check()
    
    passed_checks = sum(1 for r in self_check_results if r.passed)
    total_checks = len(self_check_results)
    
    print(f"✅ 自查完成: {passed_checks}/{total_checks} 通过")
    
    # 显示问题和建议
    for result in self_check_results:
        if not result.passed:
            print(f"❌ {result.check_type}: {len(result.issues_found)}个问题")
            for issue in result.issues_found[:3]:  # 显示前3个问题
                print(f"   - {issue}")
    
    print("\n🏥 生成系统状态报告...")
    status_report = monitor.generate_system_status_report()
    
    print(f"📈 系统健康状态:")
    for component, health in status_report["system_health"].items():
        status_icon = {"HEALTHY": "✅", "WARNING": "⚠️", "CRITICAL": "❌"}.get(health["status"], "❓")
        print(f"   {status_icon} {component}: {health['status']}")
    
    if status_report["recent_issues"]:
        print(f"\n⚠️ 最近发现的问题:")
        for issue in status_report["recent_issues"][:5]:  # 显示前5个问题
            print(f"   - {issue}")
    
    if status_report["recommendations"]:
        print(f"\n💡 建议:")
        for rec in status_report["recommendations"]:
            print(f"   - {rec}")
    
    print("\n✅ 监控系统演示完成")
    print("提示: 使用 monitor.start_monitoring() 启动持续监控")

if __name__ == "__main__":
    main()