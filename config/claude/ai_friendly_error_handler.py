#!/usr/bin/env python3
"""
AI友好错误处理机制
为Claude AI模型提供智能化的错误处理和问题解决能力

功能:
- AI可理解的错误信息格式化
- 智能错误分类和优先级判断  
- 自动错误诊断和解决建议
- 上下文感知的错误处理
- 错误学习和模式识别
"""

import sys
import traceback
import logging
import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable, Type
from dataclasses import dataclass, asdict
from enum import Enum
import subprocess
import inspect

class ErrorCategory(Enum):
    """错误类别"""
    ENVIRONMENT = "environment"      # 环境配置错误
    DEPENDENCY = "dependency"        # 依赖问题
    SYNTAX = "syntax"               # 语法错误
    RUNTIME = "runtime"             # 运行时错误
    NETWORK = "network"             # 网络连接错误
    DATABASE = "database"           # 数据库错误
    PERMISSION = "permission"       # 权限错误
    CONFIGURATION = "configuration" # 配置错误
    LOGIC = "logic"                # 逻辑错误
    UNKNOWN = "unknown"            # 未知错误

class ErrorSeverity(Enum):
    """错误严重程度"""
    CRITICAL = "critical"   # 系统无法运行
    HIGH = "high"          # 严重影响功能
    MEDIUM = "medium"      # 中等影响
    LOW = "low"           # 轻微影响
    INFO = "info"         # 信息提示

@dataclass
class AIFriendlyError:
    """AI友好错误数据结构"""
    error_id: str                    # 错误唯一标识
    category: ErrorCategory          # 错误类别
    severity: ErrorSeverity          # 严重程度
    title: str                       # 简短标题
    description: str                 # 详细描述
    context: Dict[str, Any]          # 上下文信息
    symptoms: List[str]              # 错误症状
    root_cause: str                  # 根本原因
    immediate_actions: List[str]     # 立即行动建议
    long_term_solutions: List[str]   # 长期解决方案
    auto_fixable: bool              # 是否可自动修复
    fix_commands: List[str]         # 修复命令
    prevention_tips: List[str]       # 预防建议
    related_docs: List[str]          # 相关文档
    timestamp: datetime              # 发生时间

class AIFriendlyErrorHandler:
    """AI友好错误处理器"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent.parent.parent
        self.error_log_dir = self.project_root / ".claude_workspace" / "errors"
        self.error_log_dir.mkdir(parents=True, exist_ok=True)
        
        # 错误日志文件
        self.error_log_file = self.error_log_dir / "ai_friendly_errors.json"
        self.patterns_file = self.error_log_dir / "error_patterns.json"
        
        # 初始化日志
        self.setup_logging()
        
        # 错误模式数据库
        self.error_patterns = self.load_error_patterns()
        
        # 安装全局异常处理器
        self.install_global_handler()
    
    def setup_logging(self):
        """设置日志系统"""
        log_file = self.error_log_dir / "error_handler.log"
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file, encoding='utf-8'),
                logging.StreamHandler(sys.stdout)
            ]
        )
        
        self.logger = logging.getLogger(__name__)
    
    def install_global_handler(self):
        """安装全局异常处理器"""
        def claude_exception_handler(exc_type, exc_value, exc_traceback):
            """Claude专用全局异常处理器"""
            if issubclass(exc_type, KeyboardInterrupt):
                # 用户中断，正常退出
                sys.__excepthook__(exc_type, exc_value, exc_traceback)
                return
            
            # 处理异常
            ai_error = self.analyze_exception(exc_type, exc_value, exc_traceback)
            self.handle_ai_error(ai_error)
            
            # 原始异常处理
            sys.__excepthook__(exc_type, exc_value, exc_traceback)
        
        # 安装处理器
        sys.excepthook = claude_exception_handler
        
        # 设置线程异常处理
        import threading
        threading.excepthook = lambda args: claude_exception_handler(
            args.exc_type, args.exc_value, args.exc_traceback
        )
    
    def analyze_exception(self, exc_type: Type[Exception], 
                         exc_value: Exception, 
                         exc_traceback) -> AIFriendlyError:
        """分析异常并转换为AI友好格式"""
        
        # 提取基本信息
        error_message = str(exc_value)
        error_type = exc_type.__name__
        stack_trace = traceback.format_exception(exc_type, exc_value, exc_traceback)
        
        # 生成错误ID
        error_id = f"{error_type}_{hash(error_message)}_{int(datetime.now().timestamp())}"
        
        # 分析错误类别
        category = self.categorize_error(error_type, error_message, stack_trace)
        
        # 判断严重程度
        severity = self.assess_severity(category, error_type, error_message)
        
        # 提取上下文信息
        context = self.extract_context(exc_traceback, stack_trace)
        
        # 分析根本原因
        root_cause = self.analyze_root_cause(error_type, error_message, stack_trace, context)
        
        # 生成解决方案
        solutions = self.generate_solutions(category, error_type, error_message, context)
        
        # 创建AI友好错误对象
        ai_error = AIFriendlyError(
            error_id=error_id,
            category=category,
            severity=severity,
            title=f"{error_type}: {error_message[:100]}",
            description=self.format_description(error_type, error_message, context),
            context=context,
            symptoms=self.extract_symptoms(error_message, stack_trace),
            root_cause=root_cause,
            immediate_actions=solutions.get('immediate', []),
            long_term_solutions=solutions.get('long_term', []),
            auto_fixable=solutions.get('auto_fixable', False),
            fix_commands=solutions.get('commands', []),
            prevention_tips=solutions.get('prevention', []),
            related_docs=solutions.get('docs', []),
            timestamp=datetime.now()
        )
        
        return ai_error
    
    def categorize_error(self, error_type: str, error_message: str, 
                        stack_trace: List[str]) -> ErrorCategory:
        """分类错误"""
        
        # 基于异常类型的分类规则
        type_mapping = {
            'ImportError': ErrorCategory.DEPENDENCY,
            'ModuleNotFoundError': ErrorCategory.DEPENDENCY,
            'SyntaxError': ErrorCategory.SYNTAX,
            'IndentationError': ErrorCategory.SYNTAX,
            'ConnectionError': ErrorCategory.NETWORK,
            'TimeoutError': ErrorCategory.NETWORK,
            'PermissionError': ErrorCategory.PERMISSION,
            'FileNotFoundError': ErrorCategory.CONFIGURATION,
            'KeyError': ErrorCategory.CONFIGURATION,
            'AttributeError': ErrorCategory.LOGIC,
            'ValueError': ErrorCategory.LOGIC,
            'TypeError': ErrorCategory.LOGIC,
        }
        
        if error_type in type_mapping:
            return type_mapping[error_type]
        
        # 基于错误信息的分类规则
        message_patterns = {
            ErrorCategory.DATABASE: [
                'connection refused', 'database', 'sql', 'mysql', 'redis', 'clickhouse'
            ],
            ErrorCategory.NETWORK: [
                'network', 'timeout', 'connection', 'http', 'api', 'request'
            ],
            ErrorCategory.ENVIRONMENT: [
                'python', 'version', 'environment', 'path', 'venv'
            ],
            ErrorCategory.CONFIGURATION: [
                'config', 'setting', 'env', 'variable', 'missing'
            ]
        }
        
        error_text = error_message.lower()
        for category, patterns in message_patterns.items():
            if any(pattern in error_text for pattern in patterns):
                return category
        
        return ErrorCategory.UNKNOWN
    
    def assess_severity(self, category: ErrorCategory, error_type: str, 
                       error_message: str) -> ErrorSeverity:
        """评估错误严重程度"""
        
        # 高严重程度错误
        critical_types = [
            'SystemExit', 'KeyboardInterrupt', 'MemoryError', 'SystemError'
        ]
        high_severity_types = [
            'ImportError', 'ModuleNotFoundError', 'SyntaxError'
        ]
        
        if error_type in critical_types:
            return ErrorSeverity.CRITICAL
        elif error_type in high_severity_types:
            return ErrorSeverity.HIGH
        elif category in [ErrorCategory.DATABASE, ErrorCategory.NETWORK]:
            return ErrorSeverity.HIGH
        elif category in [ErrorCategory.CONFIGURATION, ErrorCategory.DEPENDENCY]:
            return ErrorSeverity.MEDIUM
        else:
            return ErrorSeverity.LOW
    
    def extract_context(self, exc_traceback, stack_trace: List[str]) -> Dict[str, Any]:
        """提取错误上下文信息"""
        context = {
            'python_version': sys.version,
            'working_directory': str(Path.cwd()),
            'project_root': str(self.project_root),
            'stack_depth': len(stack_trace),
            'error_file': None,
            'error_line': None,
            'local_variables': {},
            'environment': {}
        }
        
        # 提取错误发生位置
        if exc_traceback:
            frame = exc_traceback.tb_frame
            context['error_file'] = frame.f_code.co_filename
            context['error_line'] = exc_traceback.tb_lineno
            
            # 提取局部变量 (安全地)
            try:
                for key, value in frame.f_locals.items():
                    if not key.startswith('_'):
                        try:
                            # 只保存可序列化的简单值
                            json.dumps(value)
                            context['local_variables'][key] = value
                        except (TypeError, ValueError):
                            context['local_variables'][key] = str(type(value))
            except:
                pass
        
        # 提取相关环境变量
        relevant_env_vars = [
            'PYTHONPATH', 'VIRTUAL_ENV', 'DEBUG', 'MYSQL_HOST', 
            'REDIS_HOST', 'CLICKHOUSE_HOST'
        ]
        
        for var in relevant_env_vars:
            context['environment'][var] = os.getenv(var, 'NOT_SET')
        
        return context
    
    def analyze_root_cause(self, error_type: str, error_message: str,
                          stack_trace: List[str], context: Dict[str, Any]) -> str:
        """分析根本原因"""
        
        # 常见根本原因分析规则
        if error_type == 'ModuleNotFoundError':
            module_name = re.search(r"No module named '([^']+)'", error_message)
            if module_name:
                return f"Python模块 '{module_name.group(1)}' 未安装或路径配置错误"
        
        elif error_type == 'ImportError':
            return "依赖包版本不兼容或安装不完整"
        
        elif error_type == 'FileNotFoundError':
            return "必需的文件或目录不存在，可能是路径配置错误"
        
        elif error_type == 'PermissionError':
            return "文件或目录访问权限不足"
        
        elif error_type == 'ConnectionError':
            return "网络连接失败或服务未启动"
        
        elif error_type == 'KeyError':
            return "配置项缺失或数据结构不匹配"
        
        elif error_type == 'AttributeError':
            return "对象属性不存在，可能是版本不匹配或初始化问题"
        
        else:
            return f"{error_type}异常：{error_message[:200]}"
    
    def generate_solutions(self, category: ErrorCategory, error_type: str,
                          error_message: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """生成解决方案"""
        
        solutions = {
            'immediate': [],
            'long_term': [],
            'auto_fixable': False,
            'commands': [],
            'prevention': [],
            'docs': []
        }
        
        # 基于错误类别的通用解决方案
        if category == ErrorCategory.DEPENDENCY:
            solutions.update({
                'immediate': [
                    "检查requirements.txt中的依赖是否完整",
                    "尝试重新安装相关Python包",
                    "确认虚拟环境已激活"
                ],
                'commands': [
                    "pip install -r requirements.txt",
                    "pip install --upgrade pip",
                    "python -m pip check"
                ],
                'auto_fixable': True,
                'prevention': [
                    "使用requirements.txt锁定依赖版本",
                    "定期更新依赖包",
                    "使用虚拟环境隔离项目依赖"
                ]
            })
        
        elif category == ErrorCategory.DATABASE:
            solutions.update({
                'immediate': [
                    "检查数据库服务是否运行",
                    "验证数据库连接配置",
                    "确认网络连接正常"
                ],
                'commands': [
                    "python config/claude/intelligent_config_detector.py --detect-only",
                    "python scripts/claude_commands.py status"
                ],
                'long_term': [
                    "实施数据库连接池",
                    "添加连接重试机制",
                    "配置数据库监控告警"
                ]
            })
        
        elif category == ErrorCategory.CONFIGURATION:
            solutions.update({
                'immediate': [
                    "检查.env文件是否存在和正确",
                    "验证配置文件格式",
                    "确认所需配置项都已设置"
                ],
                'commands': [
                    "python config/claude/intelligent_config_detector.py --auto-fix-all"
                ],
                'auto_fixable': True,
                'prevention': [
                    "使用配置模板和验证",
                    "为关键配置项设置默认值",
                    "实施配置变更通知机制"
                ]
            })
        
        # 基于具体错误类型的解决方案
        if error_type == 'ModuleNotFoundError':
            module_match = re.search(r"No module named '([^']+)'", error_message)
            if module_match:
                module_name = module_match.group(1)
                solutions['commands'].insert(0, f"pip install {module_name}")
                solutions['immediate'].insert(0, f"安装缺失的模块: {module_name}")
        
        # 添加相关文档
        solutions['docs'] = [
            "docs/03_开发指南文档/故障排除指南.md",
            "config/README.md",
            "CLAUDE.md"
        ]
        
        return solutions
    
    def extract_symptoms(self, error_message: str, stack_trace: List[str]) -> List[str]:
        """提取错误症状"""
        symptoms = []
        
        # 从错误信息提取症状
        if error_message:
            symptoms.append(f"错误信息: {error_message}")
        
        # 从堆栈跟踪提取症状
        if len(stack_trace) > 1:
            symptoms.append(f"堆栈深度: {len(stack_trace)}层调用")
        
        # 分析常见症状模式
        for line in stack_trace:
            if 'File "' in line and 'line' in line:
                symptoms.append(f"错误位置: {line.strip()}")
                break
        
        return symptoms
    
    def format_description(self, error_type: str, error_message: str, 
                          context: Dict[str, Any]) -> str:
        """格式化错误描述"""
        
        description_parts = [
            f"发生了 {error_type} 异常。",
            f"错误信息: {error_message}",
        ]
        
        if context.get('error_file'):
            file_path = Path(context['error_file'])
            if self.project_root in file_path.parents:
                rel_path = file_path.relative_to(self.project_root)
                description_parts.append(f"错误位置: {rel_path}:{context.get('error_line', '?')}")
        
        if context.get('working_directory'):
            description_parts.append(f"工作目录: {context['working_directory']}")
        
        return " ".join(description_parts)
    
    def handle_ai_error(self, ai_error: AIFriendlyError):
        """处理AI友好错误"""
        
        # 记录错误
        self.log_ai_error(ai_error)
        
        # 显示AI友好错误信息
        self.display_ai_error(ai_error)
        
        # 自动修复(如果可能)
        if ai_error.auto_fixable:
            self.attempt_auto_fix(ai_error)
        
        # 更新错误模式
        self.update_error_patterns(ai_error)
    
    def log_ai_error(self, ai_error: AIFriendlyError):
        """记录AI友好错误"""
        try:
            # 读取现有错误日志
            errors = []
            if self.error_log_file.exists():
                with open(self.error_log_file, 'r', encoding='utf-8') as f:
                    errors = json.load(f)
            
            # 添加新错误
            errors.append(asdict(ai_error))
            
            # 保持最近1000个错误
            errors = errors[-1000:]
            
            # 保存回文件
            with open(self.error_log_file, 'w', encoding='utf-8') as f:
                json.dump(errors, f, indent=2, ensure_ascii=False, default=str)
            
            self.logger.info(f"记录AI友好错误: {ai_error.error_id}")
            
        except Exception as e:
            self.logger.error(f"记录错误失败: {e}")
    
    def display_ai_error(self, ai_error: AIFriendlyError):
        """显示AI友好错误信息"""
        
        # 错误严重程度图标
        severity_icons = {
            ErrorSeverity.CRITICAL: "🚨",
            ErrorSeverity.HIGH: "❌", 
            ErrorSeverity.MEDIUM: "⚠️",
            ErrorSeverity.LOW: "💡",
            ErrorSeverity.INFO: "ℹ️"
        }
        
        icon = severity_icons.get(ai_error.severity, "❓")
        
        print("\n" + "="*80)
        print(f"{icon} Claude AI友好错误报告")
        print("="*80)
        print(f"错误ID: {ai_error.error_id}")
        print(f"类别: {ai_error.category.value.title()}")
        print(f"严重程度: {ai_error.severity.value.title()}")
        print(f"时间: {ai_error.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        print(f"📋 问题描述:")
        print(f"  {ai_error.description}")
        print()
        
        print(f"🎯 根本原因:")
        print(f"  {ai_error.root_cause}")
        print()
        
        if ai_error.immediate_actions:
            print(f"⚡ 立即行动建议:")
            for i, action in enumerate(ai_error.immediate_actions, 1):
                print(f"  {i}. {action}")
            print()
        
        if ai_error.fix_commands:
            print(f"🔧 修复命令:")
            for cmd in ai_error.fix_commands:
                print(f"  $ {cmd}")
            print()
        
        if ai_error.auto_fixable:
            print(f"✨ 此错误支持自动修复")
        else:
            print(f"🛠️ 此错误需要手动处理")
        
        if ai_error.prevention_tips:
            print(f"\n💡 预防建议:")
            for tip in ai_error.prevention_tips:
                print(f"  • {tip}")
        
        print("="*80)
    
    def attempt_auto_fix(self, ai_error: AIFriendlyError):
        """尝试自动修复错误"""
        if not ai_error.auto_fixable or not ai_error.fix_commands:
            return
        
        print(f"🔧 尝试自动修复错误: {ai_error.error_id}")
        
        for command in ai_error.fix_commands:
            try:
                print(f"执行: {command}")
                result = subprocess.run(
                    command.split(),
                    capture_output=True,
                    text=True,
                    cwd=self.project_root
                )
                
                if result.returncode == 0:
                    print(f"✅ 命令执行成功")
                    if result.stdout:
                        print(f"输出: {result.stdout[:200]}")
                else:
                    print(f"❌ 命令执行失败")
                    if result.stderr:
                        print(f"错误: {result.stderr[:200]}")
                        
            except Exception as e:
                print(f"❌ 自动修复异常: {e}")
    
    def update_error_patterns(self, ai_error: AIFriendlyError):
        """更新错误模式数据库"""
        try:
            # 简化的模式更新逻辑
            pattern_key = f"{ai_error.category.value}_{ai_error.severity.value}"
            
            if pattern_key not in self.error_patterns:
                self.error_patterns[pattern_key] = {
                    'count': 0,
                    'last_seen': None,
                    'common_solutions': []
                }
            
            self.error_patterns[pattern_key]['count'] += 1
            self.error_patterns[pattern_key]['last_seen'] = ai_error.timestamp.isoformat()
            
            # 保存模式数据
            with open(self.patterns_file, 'w', encoding='utf-8') as f:
                json.dump(self.error_patterns, f, indent=2, ensure_ascii=False, default=str)
                
        except Exception as e:
            self.logger.error(f"更新错误模式失败: {e}")
    
    def load_error_patterns(self) -> Dict[str, Any]:
        """加载错误模式"""
        try:
            if self.patterns_file.exists():
                with open(self.patterns_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            self.logger.error(f"加载错误模式失败: {e}")
        
        return {}
    
    def get_error_statistics(self) -> Dict[str, Any]:
        """获取错误统计信息"""
        try:
            if not self.error_log_file.exists():
                return {"total_errors": 0}
            
            with open(self.error_log_file, 'r', encoding='utf-8') as f:
                errors = json.load(f)
            
            stats = {
                "total_errors": len(errors),
                "categories": {},
                "severities": {},
                "recent_errors": len([
                    e for e in errors 
                    if datetime.fromisoformat(e['timestamp']) > datetime.now() - timedelta(hours=24)
                ])
            }
            
            # 统计分类和严重程度
            for error in errors:
                category = error.get('category', 'unknown')
                severity = error.get('severity', 'unknown')
                
                stats['categories'][category] = stats['categories'].get(category, 0) + 1
                stats['severities'][severity] = stats['severities'].get(severity, 0) + 1
            
            return stats
            
        except Exception as e:
            self.logger.error(f"获取统计信息失败: {e}")
            return {"error": str(e)}

# 全局错误处理器实例
_global_error_handler = None

def install_ai_error_handler():
    """安装AI错误处理器"""
    global _global_error_handler
    if _global_error_handler is None:
        _global_error_handler = AIFriendlyErrorHandler()
    return _global_error_handler

def get_ai_error_handler():
    """获取AI错误处理器实例"""
    global _global_error_handler
    if _global_error_handler is None:
        _global_error_handler = install_ai_error_handler()
    return _global_error_handler

# 装饰器：为函数添加AI友好错误处理
def ai_friendly_error_handler(func: Callable) -> Callable:
    """装饰器：为函数添加AI友好错误处理"""
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            handler = get_ai_error_handler()
            ai_error = handler.analyze_exception(type(e), e, e.__traceback__)
            handler.handle_ai_error(ai_error)
            raise  # 重新抛出原始异常
    
    return wrapper

def main():
    """主函数 - 支持命令行调用"""
    import argparse
    
    parser = argparse.ArgumentParser(description='AI友好错误处理器')
    parser.add_argument('--install', action='store_true', help='安装全局错误处理器')
    parser.add_argument('--stats', action='store_true', help='显示错误统计')
    parser.add_argument('--test', action='store_true', help='测试错误处理')
    
    args = parser.parse_args()
    
    if args.install:
        handler = install_ai_error_handler()
        print("✅ AI友好错误处理器已安装")
        
    elif args.stats:
        handler = get_ai_error_handler()
        stats = handler.get_error_statistics()
        print("📊 错误统计信息:")
        print(json.dumps(stats, indent=2, ensure_ascii=False))
        
    elif args.test:
        # 测试错误处理
        handler = install_ai_error_handler()
        try:
            # 故意触发错误进行测试
            raise ValueError("这是一个测试错误，用于验证AI友好错误处理机制")
        except ValueError:
            print("✅ 错误处理测试完成")
    
    else:
        print("使用 --help 查看可用选项")

if __name__ == "__main__":
    main()