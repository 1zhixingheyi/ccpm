#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: validate_config_consistency.py
Author: lianghuakaifa_v2 开发团队
Created: 2025-08-31
Version: v1.0

Description:
    配置一致性验证工具（无外部依赖版本）
    
    核心功能:
    - 检查所有配置文件的一致性
    - 验证ClickHouse数据库名称统一性
    - 检查端口配置正确性
    - 生成配置修复建议
"""

import os
import sys
import json
import re
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime

# 添加项目根目录到路径
sys.path.append(str(Path(__file__).parent.parent))

class ConfigConsistencyValidator:
    """配置一致性验证器"""
    
    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.config_files = []
        self.validation_results = []
        
        # 预期的标准配置值
        self.standard_config = {
            "clickhouse": {
                "database": "lianghua_clickhouse",
                "port": 9000,  # TCP端口
                "user": "default",
                "password": "860721"
            },
            "mysql": {
                "database": "lianghua_mysql",
                "port": 3306,
                "user": "root",
                "password": "860721"
            },
            "redis": {
                "host": "localhost",
                "port": 6379,
                "password": None
            },
            "minio": {
                "host": "localhost",
                "port": 9001,  # API端口
                "access_key": "lianghua_minio",
                "secret_key": "liuyan860721",
                "bucket": "lianghua-minio"
            }
        }
    
    def find_config_files(self) -> List[Path]:
        """查找所有配置文件"""
        config_patterns = [
            "**/*config*.py",
            "**/settings*.py",
            "**/*database*.py",
            "**/unified_config.py"
        ]
        
        config_files = []
        for pattern in config_patterns:
            config_files.extend(self.project_root.glob(pattern))
        
        # 排除不相关的文件
        exclude_patterns = ["__pycache__", "test_", "tests/", ".git/"]
        filtered_files = []
        
        for file_path in config_files:
            if not any(exclude in str(file_path) for exclude in exclude_patterns):
                filtered_files.append(file_path)
        
        self.config_files = filtered_files
        return filtered_files
    
    def validate_file_consistency(self, file_path: Path) -> Dict[str, Any]:
        """验证单个文件的配置一致性"""
        result = {
            "file": str(file_path.relative_to(self.project_root)),
            "issues": [],
            "warnings": [],
            "suggestions": [],
            "is_valid": True
        }
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 检查ClickHouse配置
            self._check_clickhouse_config(content, result)
            
            # 检查MySQL配置
            self._check_mysql_config(content, result)
            
            # 检查Redis配置
            self._check_redis_config(content, result)
            
            # 检查MinIO配置
            self._check_minio_config(content, result)
            
            # 检查端口冲突
            self._check_port_conflicts(content, result)
            
            if result["issues"]:
                result["is_valid"] = False
                
        except Exception as e:
            result["issues"].append(f"文件读取失败: {str(e)}")
            result["is_valid"] = False
        
        return result
    
    def _check_clickhouse_config(self, content: str, result: Dict):
        """检查ClickHouse配置"""
        # 检查数据库名称
        db_patterns = [
            r'database["\s]*[=:]["\s]*[\'"]?([^\'"\s,}]+)[\'"]?',
            r'CLICKHOUSE_DATABASE["\s]*[=:]["\s]*[\'"]?([^\'"\s,}]+)[\'"]?',
            r'[\'"]database[\'"]["\s]*:["\s]*[\'"]([^\'"\s,}]+)[\'"]'
        ]
        
        for pattern in db_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            for match in matches:
                if match == "default" and "clickhouse" in content.lower():
                    result["issues"].append(
                        f"ClickHouse数据库名称使用默认值 'default'，应为 '{self.standard_config['clickhouse']['database']}'"
                    )
                elif match != self.standard_config['clickhouse']['database'] and "clickhouse" in content.lower():
                    result["warnings"].append(
                        f"ClickHouse数据库名称 '{match}' 可能不一致"
                    )
        
        # 检查端口配置
        port_patterns = [
            r'port["\s]*[=:]["\s]*(\d+)',
            r'CLICKHOUSE_PORT["\s]*[=:]["\s]*(\d+)'
        ]
        
        for pattern in port_patterns:
            matches = re.findall(pattern, content)
            for match in matches:
                port = int(match)
                if port == 8123 and "clickhouse" in content.lower():
                    result["warnings"].append(
                        f"ClickHouse使用HTTP端口 {port}，建议使用TCP端口 {self.standard_config['clickhouse']['port']}"
                    )
    
    def _check_mysql_config(self, content: str, result: Dict):
        """检查MySQL配置"""
        if "mysql" in content.lower():
            db_patterns = [
                r'database["\s]*[=:]["\s]*[\'"]?([^\'"\s,}]+)[\'"]?',
                r'MYSQL_DATABASE["\s]*[=:]["\s]*[\'"]?([^\'"\s,}]+)[\'"]?'
            ]
            
            for pattern in db_patterns:
                matches = re.findall(pattern, content, re.IGNORECASE)
                for match in matches:
                    if match != self.standard_config['mysql']['database']:
                        result["warnings"].append(
                            f"MySQL数据库名称 '{match}' 可能需要统一为 '{self.standard_config['mysql']['database']}'"
                        )
    
    def _check_redis_config(self, content: str, result: Dict):
        """检查Redis配置"""
        if "redis" in content.lower():
            # 检查端口
            port_matches = re.findall(r'port["\s]*[=:]["\s]*(\d+)', content)
            for match in port_matches:
                port = int(match)
                if port != self.standard_config['redis']['port']:
                    result["warnings"].append(f"Redis端口 {port} 非标准值")
    
    def _check_minio_config(self, content: str, result: Dict):
        """检查MinIO配置"""
        if "minio" in content.lower():
            # 检查端口冲突
            port_matches = re.findall(r'port["\s]*[=:]["\s]*(\d+)', content)
            for match in port_matches:
                port = int(match)
                if port == 9000:
                    result["issues"].append(
                        f"MinIO不应使用端口9000（与ClickHouse TCP端口冲突），建议使用{self.standard_config['minio']['port']}"
                    )
    
    def _check_port_conflicts(self, content: str, result: Dict):
        """检查端口冲突"""
        port_usage = {}
        
        # 提取所有端口配置
        port_matches = re.findall(r'port["\s]*[=:]["\s]*(\d+)', content)
        for port_str in port_matches:
            port = int(port_str)
            if port in port_usage:
                port_usage[port] += 1
            else:
                port_usage[port] = 1
        
        # 检查冲突
        for port, count in port_usage.items():
            if count > 1:
                result["issues"].append(f"端口 {port} 被多次定义")
    
    def validate_all_configs(self) -> Dict[str, Any]:
        """验证所有配置文件"""
        print("🔍 开始配置一致性验证...")
        
        # 查找配置文件
        config_files = self.find_config_files()
        print(f"发现 {len(config_files)} 个配置文件")
        
        validation_summary = {
            "timestamp": datetime.now().isoformat(),
            "total_files": len(config_files),
            "valid_files": 0,
            "invalid_files": 0,
            "file_results": [],
            "global_issues": [],
            "recommendations": []
        }
        
        # 验证每个文件
        for file_path in config_files:
            print(f"检查: {file_path.relative_to(self.project_root)}")
            result = self.validate_file_consistency(file_path)
            validation_summary["file_results"].append(result)
            
            if result["is_valid"]:
                validation_summary["valid_files"] += 1
            else:
                validation_summary["invalid_files"] += 1
        
        # 全局问题分析
        self._analyze_global_issues(validation_summary)
        
        # 生成修复建议
        self._generate_recommendations(validation_summary)
        
        return validation_summary
    
    def _analyze_global_issues(self, summary: Dict):
        """分析全局配置问题"""
        all_clickhouse_dbs = set()
        all_mysql_dbs = set()
        
        for result in summary["file_results"]:
            file_path = result["file"]
            
            # 收集所有ClickHouse数据库名称
            with open(self.project_root / file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                
            if "clickhouse" in content.lower():
                db_matches = re.findall(
                    r'database["\s]*[=:]["\s]*[\'"]?([^\'"\s,}]+)[\'"]?', 
                    content, re.IGNORECASE
                )
                all_clickhouse_dbs.update(db_matches)
        
        # 检查数据库名称一致性
        if len(all_clickhouse_dbs) > 1:
            summary["global_issues"].append(
                f"ClickHouse数据库名称不统一: {list(all_clickhouse_dbs)}"
            )
    
    def _generate_recommendations(self, summary: Dict):
        """生成修复建议"""
        recommendations = []
        
        # 基于问题生成建议
        issue_count = summary["invalid_files"]
        if issue_count > 0:
            recommendations.append(f"需要修复 {issue_count} 个配置文件中的问题")
        
        # ClickHouse相关建议
        has_clickhouse_issues = any(
            "ClickHouse" in str(result.get("issues", [])) or 
            "clickhouse" in str(result.get("warnings", []))
            for result in summary["file_results"]
        )
        
        if has_clickhouse_issues:
            recommendations.extend([
                "统一ClickHouse数据库名称为 'lianghua_clickhouse'",
                "确保ClickHouse使用TCP端口9000进行Python客户端连接",
                "HTTP端口8123仅用于Web界面访问"
            ])
        
        # 端口冲突建议
        has_port_conflicts = any(
            "端口" in str(result.get("issues", []))
            for result in summary["file_results"]
        )
        
        if has_port_conflicts:
            recommendations.extend([
                "解决端口冲突问题",
                "MinIO使用9001端口，避免与ClickHouse 9000端口冲突"
            ])
        
        summary["recommendations"] = recommendations
    
    def print_validation_report(self, summary: Dict):
        """打印验证报告"""
        print("\n" + "="*80)
        print("📋 配置一致性验证报告")
        print("="*80)
        print(f"验证时间: {summary['timestamp']}")
        print(f"总文件数: {summary['total_files']}")
        print(f"有效文件: {summary['valid_files']}")
        print(f"问题文件: {summary['invalid_files']}")
        print()
        
        # 文件详情
        if summary['file_results']:
            print("📁 文件验证详情:")
            for result in summary['file_results']:
                status = "✅" if result['is_valid'] else "❌"
                print(f"  {status} {result['file']}")
                
                if result['issues']:
                    for issue in result['issues']:
                        print(f"    ❌ {issue}")
                
                if result['warnings']:
                    for warning in result['warnings']:
                        print(f"    ⚠️  {warning}")
            print()
        
        # 全局问题
        if summary.get('global_issues'):
            print("🌐 全局配置问题:")
            for issue in summary['global_issues']:
                print(f"  ❌ {issue}")
            print()
        
        # 修复建议
        if summary.get('recommendations'):
            print("💡 修复建议:")
            for i, rec in enumerate(summary['recommendations'], 1):
                print(f"  {i}. {rec}")
            print()
        
        print("="*80)

def main():
    """主函数"""
    project_root = Path(__file__).parent.parent
    print(f"🚀 启动配置一致性验证器")
    print(f"项目根目录: {project_root}")
    
    validator = ConfigConsistencyValidator(project_root)
    
    try:
        # 执行验证
        summary = validator.validate_all_configs()
        
        # 打印报告
        validator.print_validation_report(summary)
        
        # 保存报告
        report_file = Path(__file__).parent / "config_validation_report.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(summary, f, indent=2, ensure_ascii=False, default=str)
        
        print(f"📄 详细报告已保存至: {report_file}")
        
        # 返回退出码
        if summary['invalid_files'] > 0 or summary.get('global_issues'):
            print("❌ 发现配置问题")
            return 1
        else:
            print("✅ 所有配置文件通过验证")
            return 0
            
    except Exception as e:
        print(f"❌ 验证过程异常: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())