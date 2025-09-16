#!/usr/bin/env python3
"""
Claude专用智能配置检测和自动修复系统
为Claude AI模型提供智能化的配置管理能力

功能:
- 自动检测配置问题和缺失项
- 智能建议最优配置方案
- 一键自动修复常见配置问题
- 生成Claude可读的配置报告
"""

import os
import json
import yaml
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
import subprocess
import socket
from dataclasses import dataclass
from enum import Enum

class ConfigSeverity(Enum):
    """配置问题严重程度"""
    CRITICAL = "critical"    # 阻止系统运行
    HIGH = "high"           # 严重影响功能
    MEDIUM = "medium"       # 影响性能或体验
    LOW = "low"            # 建议优化
    INFO = "info"          # 信息性提示

@dataclass
class ConfigIssue:
    """配置问题数据结构"""
    category: str           # 配置类别
    issue: str             # 问题描述
    severity: ConfigSeverity  # 严重程度
    current_value: Any     # 当前值
    suggested_value: Any   # 建议值
    auto_fixable: bool     # 是否可自动修复
    fix_command: Optional[str] = None  # 修复命令

class IntelligentConfigDetector:
    """Claude专用智能配置检测器"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent.parent.parent
        self.config_root = self.project_root / "config"
        self.issues: List[ConfigIssue] = []
        
        # 预期配置标准
        self.expected_configs = {
            "database": {
                "redis_host": "localhost",
                "redis_port": 6379,
                "clickhouse_host": "127.0.0.1", 
                "clickhouse_port": 9000,
                "mysql_host": "localhost",
                "mysql_port": 3306,
                "minio_host": "localhost",
                "minio_port": 9001
            },
            "environment": {
                "python_version": "3.10+",
                "encoding": "utf-8",
                "timezone": "Asia/Shanghai"
            },
            "development": {
                "debug": True,
                "auto_reload": True,
                "log_level": "INFO"
            }
        }
    
    def detect_all_issues(self) -> List[ConfigIssue]:
        """检测所有配置问题"""
        print("🔍 开始智能配置检测...")
        
        self.issues.clear()
        
        # 检测各类配置问题
        self.detect_database_config()
        self.detect_environment_config()
        self.detect_dependency_config()
        self.detect_file_structure()
        self.detect_permissions()
        
        return self.issues
    
    def detect_database_config(self):
        """检测数据库配置"""
        print("📊 检测数据库配置...")
        
        # 检查端口可用性
        db_ports = {
            "Redis": 6379,
            "ClickHouse": 9000,
            "MySQL": 3306,
            "MinIO": 9001
        }
        
        for db_name, port in db_ports.items():
            if not self.is_port_accessible("localhost", port):
                self.issues.append(ConfigIssue(
                    category="数据库连接",
                    issue=f"{db_name}服务未运行或端口{port}不可访问",
                    severity=ConfigSeverity.HIGH,
                    current_value=f"端口{port}不可访问",
                    suggested_value=f"启动{db_name}服务",
                    auto_fixable=False,
                    fix_command=f"# 请手动启动{db_name}服务"
                ))
        
        # 检查环境变量
        required_env_vars = [
            "MYSQL_HOST", "MYSQL_PORT", "MYSQL_USER", "MYSQL_PASSWORD",
            "REDIS_HOST", "REDIS_PORT",
            "CLICKHOUSE_HOST", "CLICKHOUSE_PORT",
            "MINIO_HOST", "MINIO_PORT", "MINIO_ACCESS_KEY"
        ]
        
        missing_env_vars = []
        for var in required_env_vars:
            if not os.getenv(var):
                missing_env_vars.append(var)
        
        if missing_env_vars:
            self.issues.append(ConfigIssue(
                category="环境变量",
                issue="缺少必需的数据库环境变量",
                severity=ConfigSeverity.MEDIUM,
                current_value=f"缺失: {', '.join(missing_env_vars)}",
                suggested_value="设置完整的数据库环境变量",
                auto_fixable=True,
                fix_command="auto_create_env_template"
            ))
    
    def detect_environment_config(self):
        """检测环境配置"""
        print("🐍 检测Python环境配置...")
        
        # Python版本检查
        python_version = self.get_python_version()
        if python_version and python_version < (3, 10):
            self.issues.append(ConfigIssue(
                category="Python环境",
                issue="Python版本过低",
                severity=ConfigSeverity.HIGH,
                current_value=f"Python {python_version[0]}.{python_version[1]}",
                suggested_value="Python 3.10+",
                auto_fixable=False,
                fix_command="# 请升级Python到3.10或更高版本"
            ))
        
        # 虚拟环境检查
        if not os.getenv("VIRTUAL_ENV"):
            self.issues.append(ConfigIssue(
                category="Python环境",
                issue="未激活虚拟环境",
                severity=ConfigSeverity.MEDIUM,
                current_value="系统Python环境",
                suggested_value="激活虚拟环境",
                auto_fixable=False,
                fix_command="python -m venv .venv && source .venv/bin/activate"
            ))
        
        # 编码设置检查
        if os.getenv("PYTHONIOENCODING") != "utf-8":
            self.issues.append(ConfigIssue(
                category="环境变量",
                issue="Python IO编码未设置为UTF-8",
                severity=ConfigSeverity.LOW,
                current_value=os.getenv("PYTHONIOENCODING", "未设置"),
                suggested_value="utf-8",
                auto_fixable=True,
                fix_command="export PYTHONIOENCODING=utf-8"
            ))
    
    def detect_dependency_config(self):
        """检测依赖配置"""
        print("📦 检测依赖配置...")
        
        # 检查关键Python包
        critical_packages = [
            "fastapi", "uvicorn", "pydantic", "sqlalchemy", 
            "redis", "clickhouse-driver", "pymysql", "minio"
        ]
        
        missing_packages = []
        for package in critical_packages:
            if not self.is_package_installed(package):
                missing_packages.append(package)
        
        if missing_packages:
            self.issues.append(ConfigIssue(
                category="Python依赖",
                issue="缺少关键Python包",
                severity=ConfigSeverity.HIGH,
                current_value=f"缺失: {', '.join(missing_packages)}",
                suggested_value="安装所有必需包",
                auto_fixable=True,
                fix_command=f"pip install {' '.join(missing_packages)}"
            ))
        
        # 检查前端依赖
        ui_path = self.project_root / "L_UI" / "web_dashboard"
        if ui_path.exists():
            package_json = ui_path / "package.json"
            node_modules = ui_path / "node_modules"
            
            if package_json.exists() and not node_modules.exists():
                self.issues.append(ConfigIssue(
                    category="前端依赖",
                    issue="前端依赖未安装",
                    severity=ConfigSeverity.MEDIUM,
                    current_value="node_modules目录不存在",
                    suggested_value="运行npm install",
                    auto_fixable=True,
                    fix_command="cd L_UI/web_dashboard && npm install"
                ))
    
    def detect_file_structure(self):
        """检测文件结构"""
        print("📁 检测项目文件结构...")
        
        # 检查五层架构完整性
        required_layers = [
            "L_UI",
            "L_GATEWAY",
            "L_SERVICE",
            "L_ADAPTER",
            "L_STORAGE"
        ]
        
        missing_layers = []
        for layer in required_layers:
            layer_path = self.project_root / layer
            if not layer_path.exists():
                missing_layers.append(layer)
        
        if missing_layers:
            self.issues.append(ConfigIssue(
                category="项目结构",
                issue="五层架构不完整",
                severity=ConfigSeverity.CRITICAL,
                current_value=f"缺失: {', '.join(missing_layers)}",
                suggested_value="创建完整的五层架构",
                auto_fixable=True,
                fix_command="auto_create_layer_structure"
            ))
        
        # 检查配置文件
        config_files = [
            "config/settings.py",
            "config/database.py",
            ".env.template"
        ]
        
        missing_configs = []
        for config_file in config_files:
            config_path = self.project_root / config_file
            if not config_path.exists():
                missing_configs.append(config_file)
        
        if missing_configs:
            self.issues.append(ConfigIssue(
                category="配置文件",
                issue="缺少重要配置文件",
                severity=ConfigSeverity.MEDIUM,
                current_value=f"缺失: {', '.join(missing_configs)}",
                suggested_value="创建标准配置文件",
                auto_fixable=True,
                fix_command="auto_create_config_files"
            ))
    
    def detect_permissions(self):
        """检测文件权限"""
        print("🔒 检测文件权限...")
        
        # 检查脚本执行权限
        script_files = list(self.project_root.glob("scripts/*.py"))
        for script_file in script_files:
            if not os.access(script_file, os.X_OK):
                self.issues.append(ConfigIssue(
                    category="文件权限",
                    issue=f"脚本文件缺少执行权限: {script_file.name}",
                    severity=ConfigSeverity.LOW,
                    current_value="无执行权限",
                    suggested_value="添加执行权限",
                    auto_fixable=True,
                    fix_command=f"chmod +x {script_file}"
                ))
    
    def auto_fix_issues(self, auto_fix_all: bool = False) -> Dict[str, bool]:
        """自动修复可修复的问题"""
        print("🔧 开始自动修复配置问题...")
        
        fix_results = {}
        
        for issue in self.issues:
            if not issue.auto_fixable:
                continue
                
            if not auto_fix_all:
                # 询问用户是否修复
                response = input(f"是否修复: {issue.issue} ? (y/n/a=all): ").lower()
                if response == 'a':
                    auto_fix_all = True
                elif response != 'y':
                    continue
            
            print(f"🔧 修复: {issue.issue}")
            
            try:
                success = self.execute_fix(issue)
                fix_results[issue.issue] = success
                
                if success:
                    print(f"✅ 修复成功: {issue.issue}")
                else:
                    print(f"❌ 修复失败: {issue.issue}")
                    
            except Exception as e:
                print(f"❌ 修复异常: {issue.issue} - {e}")
                fix_results[issue.issue] = False
        
        return fix_results
    
    def execute_fix(self, issue: ConfigIssue) -> bool:
        """执行具体的修复操作"""
        if issue.fix_command == "auto_create_env_template":
            return self.create_env_template()
        elif issue.fix_command == "auto_create_layer_structure":
            return self.create_layer_structure()
        elif issue.fix_command == "auto_create_config_files":
            return self.create_config_files()
        elif issue.fix_command.startswith("pip install"):
            return self.run_command(issue.fix_command.split())
        elif issue.fix_command.startswith("chmod"):
            return self.run_command(issue.fix_command.split())
        else:
            print(f"⚠️ 需要手动执行: {issue.fix_command}")
            return False
    
    def create_env_template(self) -> bool:
        """创建环境变量模板文件"""
        env_content = """# lianghuakaifa_v2 环境配置文件
# 复制为.env文件并填入实际值

# 数据库配置
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=860721
MYSQL_DATABASE=lianghua_mysql

REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_PASSWORD=
REDIS_DB=0

CLICKHOUSE_HOST=localhost
CLICKHOUSE_PORT=9000
CLICKHOUSE_HTTP_PORT=8123
CLICKHOUSE_USER=default
CLICKHOUSE_PASSWORD=860721
CLICKHOUSE_DATABASE=default

MINIO_HOST=localhost
MINIO_PORT=9001
MINIO_ACCESS_KEY=lianghua_minio
MINIO_SECRET_KEY=liuyan860721
MINIO_BUCKET=lianghua-minio

# Python环境
PYTHONIOENCODING=utf-8
PYTHONPATH=.

# 开发环境
DEBUG=True
LOG_LEVEL=INFO
"""
        
        try:
            env_file = self.project_root / ".env.template"
            with open(env_file, 'w', encoding='utf-8') as f:
                f.write(env_content)
            print(f"✅ 创建环境模板: {env_file}")
            return True
        except Exception as e:
            print(f"❌ 创建环境模板失败: {e}")
            return False
    
    def create_layer_structure(self) -> bool:
        """创建五层架构目录结构"""
        layers = [
            "L_UI",
            "L_GATEWAY/api_gateway/src",
            "L_SERVICE/services",
            "L_ADAPTER/adapters",
            "L_STORAGE/managers"
        ]
        
        try:
            for layer in layers:
                layer_path = self.project_root / layer
                layer_path.mkdir(parents=True, exist_ok=True)
                
                # 创建__init__.py文件
                init_file = layer_path / "__init__.py"
                if not init_file.exists():
                    init_file.write_text(f'"""五层架构 - {layer.split("/")[0]}"""\n', encoding='utf-8')
            
            print("✅ 创建五层架构目录结构")
            return True
        except Exception as e:
            print(f"❌ 创建架构结构失败: {e}")
            return False
    
    def create_config_files(self) -> bool:
        """创建基本配置文件"""
        # 创建config目录
        config_dir = self.project_root / "config"
        config_dir.mkdir(exist_ok=True)
        
        # 基本配置文件内容
        settings_content = '''"""项目基本设置"""
import os
from pathlib import Path

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent

# 基本设置
DEBUG = os.getenv("DEBUG", "True").lower() == "true"
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# 数据库配置
DATABASE_URL = f"mysql://{os.getenv('MYSQL_USER')}:{os.getenv('MYSQL_PASSWORD')}@{os.getenv('MYSQL_HOST')}:{os.getenv('MYSQL_PORT')}/{os.getenv('MYSQL_DATABASE')}"
'''
        
        try:
            settings_file = config_dir / "settings.py"
            settings_file.write_text(settings_content, encoding='utf-8')
            print("✅ 创建配置文件")
            return True
        except Exception as e:
            print(f"❌ 创建配置文件失败: {e}")
            return False
    
    def generate_claude_report(self) -> str:
        """生成Claude可读的配置报告"""
        report = ["# Claude配置检测报告", ""]
        
        # 按严重程度分类
        severity_groups = {}
        for issue in self.issues:
            severity = issue.severity.value
            if severity not in severity_groups:
                severity_groups[severity] = []
            severity_groups[severity].append(issue)
        
        # 生成分类报告
        severity_order = ['critical', 'high', 'medium', 'low', 'info']
        severity_icons = {
            'critical': '🚨', 'high': '❌', 'medium': '⚠️', 'low': '💡', 'info': 'ℹ️'
        }
        
        for severity in severity_order:
            if severity in severity_groups:
                issues = severity_groups[severity]
                report.append(f"## {severity_icons[severity]} {severity.upper()}级问题 ({len(issues)}项)")
                report.append("")
                
                for i, issue in enumerate(issues, 1):
                    fix_status = "🔧 可自动修复" if issue.auto_fixable else "🛠️ 需手动处理"
                    report.append(f"### {i}. {issue.issue}")
                    report.append(f"- **类别**: {issue.category}")
                    report.append(f"- **当前状态**: {issue.current_value}")
                    report.append(f"- **建议方案**: {issue.suggested_value}")
                    report.append(f"- **处理方式**: {fix_status}")
                    if issue.fix_command:
                        report.append(f"- **修复命令**: `{issue.fix_command}`")
                    report.append("")
        
        # 总结
        total_issues = len(self.issues)
        auto_fixable = sum(1 for issue in self.issues if issue.auto_fixable)
        
        report.extend([
            "## 📊 检测总结",
            f"- **总问题数**: {total_issues}",
            f"- **可自动修复**: {auto_fixable}",
            f"- **需手动处理**: {total_issues - auto_fixable}",
            "",
            "## 🚀 Claude快速修复建议",
            "```bash",
            "# 自动修复所有可修复问题",
            "python config/claude/intelligent_config_detector.py --auto-fix-all",
            "",
            "# 逐项确认修复",
            "python config/claude/intelligent_config_detector.py --interactive-fix",
            "```"
        ])
        
        return "\n".join(report)
    
    # 工具方法
    def is_port_accessible(self, host: str, port: int) -> bool:
        """检查端口是否可访问"""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.settimeout(1)
                result = sock.connect_ex((host, port))
                return result == 0
        except:
            return False
    
    def get_python_version(self) -> Optional[Tuple[int, int]]:
        """获取Python版本"""
        try:
            import sys
            return (sys.version_info.major, sys.version_info.minor)
        except:
            return None
    
    def is_package_installed(self, package: str) -> bool:
        """检查Python包是否已安装"""
        try:
            __import__(package.replace('-', '_'))
            return True
        except ImportError:
            return False
    
    def run_command(self, command: List[str]) -> bool:
        """运行命令"""
        try:
            result = subprocess.run(command, capture_output=True, text=True)
            return result.returncode == 0
        except:
            return False

def main():
    """主函数 - 支持命令行调用"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Claude智能配置检测器')
    parser.add_argument('--detect-only', action='store_true', help='仅检测不修复')
    parser.add_argument('--auto-fix-all', action='store_true', help='自动修复所有问题')
    parser.add_argument('--interactive-fix', action='store_true', help='交互式修复')
    parser.add_argument('--report-only', action='store_true', help='仅生成报告')
    
    args = parser.parse_args()
    
    detector = IntelligentConfigDetector()
    
    # 检测所有问题
    issues = detector.detect_all_issues()
    
    if not issues:
        print("🎉 恭喜! 未发现配置问题")
        return 0
    
    # 生成报告
    report = detector.generate_claude_report()
    
    if args.report_only:
        print(report)
        return 0
    
    print(f"\n📋 发现 {len(issues)} 个配置问题")
    
    # 修复问题
    if args.auto_fix_all:
        fix_results = detector.auto_fix_issues(auto_fix_all=True)
    elif args.interactive_fix:
        fix_results = detector.auto_fix_issues(auto_fix_all=False)
    elif not args.detect_only:
        print("\n使用 --auto-fix-all 或 --interactive-fix 来修复问题")
        print("\n" + report)
        return 1
    
    if not args.detect_only:
        success_count = sum(1 for success in fix_results.values() if success)
        print(f"\n✅ 成功修复 {success_count}/{len(fix_results)} 个问题")
    
    print("\n" + report)
    return 0

if __name__ == "__main__":
    import sys
    sys.exit(main())
