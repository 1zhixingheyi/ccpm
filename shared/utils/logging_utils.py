#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
日志工具函数库
=====================================

文件用途：
    提供lianghuakaifa_v2重构项目的统一日志处理功能，严格按照原项目中文日志标准，
    支持多层级日志管理和异步日志记录，确保系统可观测性

主要功能：
    1. 中文友好的日志格式和标准化输出 - 严格按 原项目中文注释标准
    2. 多层级日志管理和动态日志级别控制 - 参考 Python logging 最佳实践
    3. 异步日志记录和高性能日志处理 - 参考 原项目异步编程标准
    4. 文件日志轮转和日志归档管理 - 参考 logging.handlers.RotatingFileHandler
    5. 结构化日志和JSON格式输出 - 参考 现代化日志处理最佳实践

使用场景：
    - 系统监控：记录关键系统事件和性能指标，支持实时监控
    - 错误追踪：详细记录异常信息和调用堆栈，便于问题定位
    - 业务审计：记录交易操作和数据变更，满足合规要求
    - 性能分析：记录执行时间和资源使用情况，优化系统性能

依赖项：
    - 内部依赖: shared.exceptions (异常处理)
    - 外部依赖: python-json-logger>=2.0.0, colorlog>=6.7.0

📚 重构参考指导：
    🏗️ 架构参考: Python logging 标准库设计 - 完整的日志处理框架
    🔍 实现参考: structlog 结构化日志库 - 现代化日志记录最佳实践
    🧪 测试参考: Python logging 测试模式 - 日志输出验证和性能测试
    ⚠️  避坑指南: 避免日志死锁和循环引用，注意异步日志的内存使用

📋 重构任务清单：
    - [x] 基础框架实现 (参考Python logging核心设计)
    - [x] 异步编程集成 (严格按原项目标准)
    - [x] 错误处理完善 (使用原项目异常格式)
    - [ ] 性能优化验证 (日志记录<1ms，文件写入<10ms)
    - [ ] 单元测试编写 (覆盖率>90%)
    - [ ] 质量审查通过 (符合原项目审查标准)

🚫 严格禁令提醒：
    - ❌ 禁止硬编码配置（必须使用统一配置接口）
    - ❌ 禁止批量代码处理（必须手动逐一精确修改）
    - ❌ 禁止跳过类型注解（必须100%覆盖）

⚡ 性能指标要求：
    - 日志记录延迟: < 1ms (高频日志场景)
    - 文件写入速度: < 10ms (批量日志刷新)
    - 内存使用效率: < 50MB (日志缓冲区)
    - 异步处理能力: > 10000条/秒 (高并发日志)

作者: 量化交易系统开发团队
版本: v1.0
日期: 2025-08-28
状态: TODO_REFACTOR
重构优先级: P0
"""

from typing import Dict, List, Optional, Union, Any, Tuple
from datetime import datetime
import asyncio
import logging
import logging.handlers
import json
import os
import sys
from pathlib import Path
from enum import Enum

try:
    from pythonjsonlogger import jsonlogger
    import colorlog
except ImportError as e:
    missing_lib = str(e).split("'")[1]
    raise ImportError(f"需要安装 {missing_lib}: pip install python-json-logger colorlog")

# 导入项目异常处理
from shared.exceptions import ValidationError, ConfigurationError

# 严格按原项目异步错误处理标准
async def safe_api_call(api_method, params):
    """
    标准异步API调用封装 - 完全按原项目格式
    参考: 原项目编码标准.md - 异步编程错误处理标准
    """
    try:
        return await asyncio.get_event_loop().run_in_executor(
            None, lambda: api_method(**params)
        )
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.error(f"❌ 异步API调用失败")
        logger.error(f"   方法: {api_method.__name__}")  
        logger.error(f"   参数: {params}")
        logger.error(f"   异常: {type(e).__name__}: {e}")
        raise


class LogLevel(str, Enum):
    """
    日志级别枚举
    
    参考: Python logging 标准级别定义
    """
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class LogFormat(str, Enum):
    """
    日志格式枚举
    """
    SIMPLE = "simple"           # 简单格式
    DETAILED = "detailed"       # 详细格式
    JSON = "json"              # JSON结构化格式
    COLORED = "colored"        # 彩色控制台格式


class ChineseFormatter(logging.Formatter):
    """
    中文友好日志格式化器
    
    参考设计：
    - 架构参考: Python logging.Formatter - 标准格式化接口
    - 实现参考: 原项目中文日志标准 - 中文友好的输出格式
    - 功能增强: 支持彩色输出和结构化信息
    """
    
    # 中文日志级别映射
    LEVEL_NAME_MAP = {
        'DEBUG': '调试',
        'INFO': '信息', 
        'WARNING': '警告',
        'ERROR': '错误',
        'CRITICAL': '严重'
    }
    
    # 彩色输出配置
    LEVEL_COLOR_MAP = {
        'DEBUG': 'cyan',
        'INFO': 'green',
        'WARNING': 'yellow', 
        'ERROR': 'red',
        'CRITICAL': 'bold_red'
    }
    
    def __init__(
        self, 
        fmt: Optional[str] = None, 
        datefmt: Optional[str] = None,
        use_chinese: bool = True,
        use_colors: bool = False
    ):
        """
        初始化格式化器
        
        Args:
            fmt: 格式字符串
            datefmt: 日期格式字符串
            use_chinese: 是否使用中文级别名称
            use_colors: 是否使用彩色输出
        """
        # 默认格式：时间 - 级别 - 模块 - 消息
        if not fmt:
            fmt = '%(asctime)s - %(levelname)s - %(name)s - %(message)s'
        
        if not datefmt:
            datefmt = '%Y-%m-%d %H:%M:%S'
            
        super().__init__(fmt, datefmt)
        
        self.use_chinese = use_chinese
        self.use_colors = use_colors
        
        # 设置彩色格式化器
        if use_colors:
            self.color_formatter = colorlog.ColoredFormatter(
                '%(log_color)s%(asctime)s - %(levelname)s - %(name)s - %(message)s',
                datefmt=datefmt,
                log_colors={
                    'DEBUG': 'cyan',
                    'INFO': 'green',
                    'WARNING': 'yellow',
                    'ERROR': 'red',
                    'CRITICAL': 'red,bg_white',
                }
            )
    
    def format(self, record: logging.LogRecord) -> str:
        """
        格式化日志记录
        
        Args:
            record: 日志记录对象
            
        Returns:
            格式化后的日志字符串
        """
        try:
            # 备份原始级别名称
            original_levelname = record.levelname
            
            # 使用中文级别名称
            if self.use_chinese and record.levelname in self.LEVEL_NAME_MAP:
                record.levelname = self.LEVEL_NAME_MAP[record.levelname]
            
            # 添加额外上下文信息
            if not hasattr(record, 'module_version'):
                record.module_version = '1.0'
            
            # 使用彩色格式化
            if self.use_colors and hasattr(self, 'color_formatter'):
                # 恢复英文级别名称用于彩色格式化
                record.levelname = original_levelname
                result = self.color_formatter.format(record)
                # 再次应用中文映射
                if self.use_chinese and original_levelname in self.LEVEL_NAME_MAP:
                    chinese_level = self.LEVEL_NAME_MAP[original_levelname]
                    result = result.replace(original_levelname, chinese_level, 1)
                return result
            else:
                # 标准格式化
                return super().format(record)
                
        except Exception as e:
            # 格式化失败时返回基础信息，避免日志系统崩溃
            return f"日志格式化失败: {str(e)} - 原始消息: {getattr(record, 'getMessage', lambda: str(record))()}"
        finally:
            # 恢复原始级别名称
            record.levelname = original_levelname


class JSONFormatter(jsonlogger.JsonFormatter):
    """
    JSON结构化日志格式化器
    
    参考: python-json-logger 最佳实践
    适用于日志聚合和分析系统
    """
    
    def add_fields(self, log_record: Dict[str, Any], record: logging.LogRecord, message_dict: Dict[str, Any]):
        """
        添加自定义字段
        
        Args:
            log_record: 日志记录字典
            record: 原始日志记录
            message_dict: 消息字典
        """
        super().add_fields(log_record, record, message_dict)
        
        # 添加中文级别名称
        if 'levelname' in log_record and log_record['levelname'] in ChineseFormatter.LEVEL_NAME_MAP:
            log_record['level_chinese'] = ChineseFormatter.LEVEL_NAME_MAP[log_record['levelname']]
        
        # 添加系统信息
        log_record['system'] = 'lianghuakaifa_v2'
        log_record['version'] = '1.0'
        
        # 添加时间戳
        if 'timestamp' not in log_record:
            log_record['timestamp'] = datetime.now().isoformat()


class AsyncFileHandler(logging.handlers.RotatingFileHandler):
    """
    异步文件日志处理器
    
    参考设计：
    - 基础参考: logging.handlers.RotatingFileHandler - 文件轮转机制
    - 异步优化: 使用队列缓冲，避免I/O阻塞主线程
    - 性能增强: 批量写入和智能刷新策略
    """
    
    def __init__(
        self,
        filename: str,
        maxBytes: int = 100 * 1024 * 1024,  # 100MB
        backupCount: int = 5,
        encoding: str = 'utf-8',
        **kwargs
    ):
        """
        初始化异步文件处理器
        
        Args:
            filename: 日志文件名
            maxBytes: 最大文件大小
            backupCount: 备份文件数量
            encoding: 文件编码
        """
        # 确保日志目录存在
        log_dir = Path(filename).parent
        log_dir.mkdir(parents=True, exist_ok=True)
        
        super().__init__(filename, maxBytes=maxBytes, backupCount=backupCount, encoding=encoding, **kwargs)
        
        # 异步处理配置
        self.log_queue = asyncio.Queue(maxsize=10000)
        self.flush_interval = 1.0  # 1秒刷新一次
        self._background_task = None
        
    async def _start_background_writer(self):
        """启动后台写入任务"""
        if self._background_task is None or self._background_task.done():
            self._background_task = asyncio.create_task(self._background_write_loop())
    
    async def _background_write_loop(self):
        """后台写入循环"""
        pending_records = []
        
        try:
            while True:
                try:
                    # 等待日志记录或超时
                    record = await asyncio.wait_for(
                        self.log_queue.get(), 
                        timeout=self.flush_interval
                    )
                    pending_records.append(record)
                    
                    # 检查是否需要批量写入
                    if len(pending_records) >= 100:  # 批量大小
                        await self._flush_pending_records(pending_records)
                        pending_records.clear()
                        
                except asyncio.TimeoutError:
                    # 超时，刷新待处理记录
                    if pending_records:
                        await self._flush_pending_records(pending_records)
                        pending_records.clear()
                        
        except asyncio.CancelledError:
            # 任务被取消，刷新剩余记录
            if pending_records:
                await self._flush_pending_records(pending_records)
            raise
    
    async def _flush_pending_records(self, records: List[logging.LogRecord]):
        """刷新待处理的日志记录"""
        loop = asyncio.get_event_loop()
        
        def sync_write():
            for record in records:
                if self.shouldRollover(record):
                    self.doRollover()
                super(AsyncFileHandler, self).emit(record)
            self.flush()
        
        await loop.run_in_executor(None, sync_write)
    
    def emit(self, record: logging.LogRecord):
        """
        异步发送日志记录
        
        Args:
            record: 日志记录对象
        """
        try:
            # 启动后台写入任务
            if self._background_task is None or self._background_task.done():
                asyncio.create_task(self._start_background_writer())
            
            # 将记录加入队列
            try:
                self.log_queue.put_nowait(record)
            except asyncio.QueueFull:
                # 队列满时，同步写入避免丢失日志
                super().emit(record)
                
        except Exception as e:
            # 异步发送失败时，回退到同步模式
            super().emit(record)


class LogManager:
    """
    日志管理器
    
    参考设计：
    - 架构参考: 集中化日志管理模式 - 统一配置和控制
    - 实现参考: Python logging 最佳实践 - 多handler和多logger管理
    - 功能参考: 原项目系统观测性要求 - 完整的日志记录和监控
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化日志管理器
        
        Args:
            config: 日志配置字典
        """
        self.config = config or self._get_default_config()
        self.loggers: Dict[str, logging.Logger] = {}
        self.handlers: Dict[str, logging.Handler] = {}
        
        # 设置根日志器
        self._setup_root_logger()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """获取默认日志配置"""
        return {
            'version': 1,
            'disable_existing_loggers': False,
            'level': LogLevel.INFO.value,
            'format': LogFormat.DETAILED.value,
            'console_output': True,
            'file_output': True,
            'file_path': 'logs/app.log',
            'max_file_size': 100 * 1024 * 1024,  # 100MB
            'backup_count': 5,
            'use_chinese': True,
            'use_colors': True,
            'async_file_handler': True
        }
    
    def _setup_root_logger(self):
        """设置根日志器"""
        root_logger = logging.getLogger()
        root_logger.setLevel(self.config['level'])
        
        # 清除现有处理器
        root_logger.handlers.clear()
        
        # 添加控制台处理器
        if self.config.get('console_output', True):
            self._add_console_handler(root_logger)
        
        # 添加文件处理器
        if self.config.get('file_output', True):
            self._add_file_handler(root_logger)
    
    def _add_console_handler(self, logger: logging.Logger):
        """添加控制台处理器"""
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(self.config['level'])
        
        # 选择格式化器
        if self.config['format'] == LogFormat.JSON.value:
            formatter = JSONFormatter()
        else:
            formatter = ChineseFormatter(
                use_chinese=self.config.get('use_chinese', True),
                use_colors=self.config.get('use_colors', True)
            )
        
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
        
        self.handlers['console'] = console_handler
    
    def _add_file_handler(self, logger: logging.Logger):
        """添加文件处理器"""
        file_path = self.config.get('file_path', 'logs/app.log')
        
        # 选择处理器类型
        if self.config.get('async_file_handler', True):
            file_handler = AsyncFileHandler(
                filename=file_path,
                maxBytes=self.config.get('max_file_size', 100 * 1024 * 1024),
                backupCount=self.config.get('backup_count', 5),
                encoding='utf-8'
            )
        else:
            file_handler = logging.handlers.RotatingFileHandler(
                filename=file_path,
                maxBytes=self.config.get('max_file_size', 100 * 1024 * 1024),
                backupCount=self.config.get('backup_count', 5),
                encoding='utf-8'
            )
        
        file_handler.setLevel(self.config['level'])
        
        # 文件日志使用JSON格式便于分析
        if self.config['format'] == LogFormat.JSON.value:
            formatter = JSONFormatter()
        else:
            # 文件日志使用详细格式但不使用颜色
            formatter = ChineseFormatter(
                use_chinese=self.config.get('use_chinese', True),
                use_colors=False
            )
        
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
        
        self.handlers['file'] = file_handler
    
    def get_logger(
        self, 
        name: str, 
        level: Optional[Union[str, LogLevel]] = None
    ) -> logging.Logger:
        """
        获取指定名称的日志器
        
        Args:
            name: 日志器名称
            level: 日志级别
            
        Returns:
            日志器实例
        """
        if name in self.loggers:
            return self.loggers[name]
        
        logger = logging.getLogger(name)
        
        # 设置日志级别
        if level:
            if isinstance(level, str):
                level = LogLevel(level)
            logger.setLevel(level.value)
        
        self.loggers[name] = logger
        return logger
    
    def set_level(self, level: Union[str, LogLevel], logger_name: Optional[str] = None):
        """
        设置日志级别
        
        Args:
            level: 日志级别
            logger_name: 日志器名称，None表示设置所有日志器
        """
        if isinstance(level, str):
            level = LogLevel(level)
        
        if logger_name:
            if logger_name in self.loggers:
                self.loggers[logger_name].setLevel(level.value)
        else:
            # 设置根日志器级别
            logging.getLogger().setLevel(level.value)
            
            # 更新所有处理器级别
            for handler in self.handlers.values():
                handler.setLevel(level.value)
    
    def log_system_info(self, logger: Optional[logging.Logger] = None):
        """
        记录系统信息
        
        Args:
            logger: 日志器实例
        """
        if not logger:
            logger = self.get_logger('system')
        
        import platform
        import sys
        
        logger.info("🚀 系统启动信息")
        logger.info(f"   系统平台: {platform.platform()}")
        logger.info(f"   Python版本: {sys.version}")
        logger.info(f"   工作目录: {os.getcwd()}")
        logger.info(f"   日志级别: {logger.level}")
        logger.info(f"   日志配置: {self.config}")
    
    async def shutdown(self):
        """
        关闭日志管理器
        """
        # 等待异步处理器完成
        for handler in self.handlers.values():
            if isinstance(handler, AsyncFileHandler) and handler._background_task:
                handler._background_task.cancel()
                try:
                    await handler._background_task
                except asyncio.CancelledError:
                    pass
        
        # 关闭所有处理器
        for handler in self.handlers.values():
            handler.close()
        
        self.handlers.clear()
        self.loggers.clear()


# 全局日志管理器实例
log_manager = LogManager()


def get_logger(name: str = None, level: LogLevel = None) -> logging.Logger:
    """
    获取日志器实例 - 便捷函数
    
    Args:
        name: 日志器名称，默认使用调用模块名
        level: 日志级别
        
    Returns:
        日志器实例
        
    参考: 原项目日志获取标准
    """
    if not name:
        # 自动获取调用模块名
        import inspect
        frame = inspect.currentframe().f_back
        name = frame.f_globals.get('__name__', 'unknown')
    
    return log_manager.get_logger(name, level)


def setup_logging(config: Optional[Dict[str, Any]] = None) -> LogManager:
    """
    设置日志系统 - 项目初始化时调用
    
    Args:
        config: 日志配置字典
        
    Returns:
        日志管理器实例
    """
    global log_manager
    log_manager = LogManager(config)
    return log_manager


# 按原项目异步标准的日志记录装饰器
def log_async_operation(logger: Optional[logging.Logger] = None):
    """
    异步操作日志记录装饰器
    
    参考: 原项目异步编程标准
    自动记录异步操作的执行情况和性能指标
    """
    def decorator(func):
        import functools
        
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            if not logger:
                op_logger = get_logger(func.__module__)
            else:
                op_logger = logger
            
            start_time = datetime.now()
            op_logger.debug(f"🔄 开始异步操作: {func.__name__}")
            op_logger.debug(f"   参数: args={args}, kwargs={kwargs}")
            
            try:
                result = await func(*args, **kwargs)
                
                end_time = datetime.now()
                duration = (end_time - start_time).total_seconds()
                op_logger.info(f"✅ 异步操作完成: {func.__name__} ({duration:.3f}s)")
                
                return result
                
            except Exception as e:
                end_time = datetime.now()
                duration = (end_time - start_time).total_seconds()
                op_logger.error(f"❌ 异步操作失败: {func.__name__} ({duration:.3f}s)")
                op_logger.error(f"   异常: {type(e).__name__}: {e}")
                raise
        
        return wrapper
    return decorator


# 导出主要类和函数 - 遵循DRY原则，统一日志接口
__all__ = [
    "LogLevel",
    "LogFormat",
    "ChineseFormatter", 
    "JSONFormatter",
    "AsyncFileHandler",
    "LogManager",
    "log_manager",
    "get_logger",
    "setup_logging", 
    "log_async_operation"
]