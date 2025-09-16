"""
全架构分层日志管理核心
基于VeighNa Loguru和多库优秀设计的统一日志管理系统

File Version: v1.0
Created Date: 2025-08-29
Author: Claude-Sonnet4 (全架构日志管理专用开发者)
Purpose: 实现全架构分层日志管理，基于VeighNa Loguru + Structlog混合架构
Dependencies: loguru, structlog, asyncio, aiofiles
Status: Development
"""

import asyncio
import json
import logging
import sys
import traceback
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Dict, Any, List, Optional, Callable, Union
from dataclasses import dataclass, field
import threading
import queue
import time
import os

# 导入第三方库
try:
    from loguru import logger as loguru_logger
    LOGURU_AVAILABLE = True
except ImportError:
    LOGURU_AVAILABLE = False
    loguru_logger = None

try:
    import structlog
    STRUCTLOG_AVAILABLE = True
except ImportError:
    STRUCTLOG_AVAILABLE = False
    structlog = None

import aiofiles
from concurrent.futures import ThreadPoolExecutor


class LogLevel(Enum):
    """日志级别枚举"""
    TRACE = "TRACE"       # 最详细的追踪信息
    DEBUG = "DEBUG"       # 调试信息
    INFO = "INFO"         # 一般信息
    WARNING = "WARNING"   # 警告信息
    ERROR = "ERROR"       # 错误信息
    CRITICAL = "CRITICAL" # 严重错误信息


class LayerType(Enum):
    """五层架构枚举"""
    UI = "L_UI"           # 用户界面层
    GATEWAY = "L_GATEWAY" # API网关层
    SERVICE = "L_SERVICE" # 业务服务层
    ADAPTER = "L_ADAPTER" # 适配器层
    STORAGE = "L_STORAGE" # 存储层
    SHARED = "shared"            # 共享组件
    SYSTEM = "system"            # 系统级日志


class ComponentType(Enum):
    """组件类型枚举"""
    # UI层组件
    WEB_DASHBOARD = "web_dashboard"
    MOBILE_APP = "mobile_app"
    TRADING_TERMINAL = "trading_terminal"
    API_DOCS = "api_docs"
    
    # Gateway层组件
    API_GATEWAY = "api_gateway"
    AUTH_SERVICE = "auth_service"
    LOAD_BALANCER = "load_balancer"
    RATE_LIMITER = "rate_limiter"
    
    # Service层组件
    MARKET_DATA_SERVICE = "market_data_service"
    TRADING_SERVICE = "trading_service"
    STRATEGY_SERVICE = "strategy_service"
    RISK_SERVICE = "risk_service"
    PORTFOLIO_SERVICE = "portfolio_service"
    BACKTEST_SERVICE = "backtest_service"
    NOTIFICATION_SERVICE = "notification_service"
    
    # Adapter层组件
    DATA_ADAPTER = "data_adapter"
    STRATEGY_ADAPTER = "strategy_adapter"
    BROKER_ADAPTER = "broker_adapter"
    BACKTEST_ADAPTER = "backtest_adapter"
    
    # Storage层组件
    HOT_STORAGE = "hot_storage"
    WARM_STORAGE = "warm_storage"
    COOL_STORAGE = "cool_storage"
    COLD_STORAGE = "cold_storage"
    STORAGE_ROUTER = "storage_router"
    
    # 系统组件
    CONFIG_MANAGER = "config_manager"
    HEALTH_MONITOR = "health_monitor"
    METRICS_COLLECTOR = "metrics_collector"


@dataclass
class LogRecord:
    """日志记录数据结构"""
    timestamp: datetime
    level: LogLevel
    layer: LayerType
    component: ComponentType
    message: str
    
    # 可选字段
    event_id: Optional[str] = None
    trace_id: Optional[str] = None
    request_id: Optional[str] = None
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    
    # 上下文数据
    context: Dict[str, Any] = field(default_factory=dict)
    extra: Dict[str, Any] = field(default_factory=dict)
    
    # 错误信息
    exception: Optional[Exception] = None
    traceback: Optional[str] = None
    
    # 性能指标
    duration: Optional[float] = None
    memory_usage: Optional[int] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "timestamp": self.timestamp.isoformat(),
            "level": self.level.value,
            "layer": self.layer.value,
            "component": self.component.value,
            "message": self.message,
            "event_id": self.event_id,
            "trace_id": self.trace_id,
            "request_id": self.request_id,
            "user_id": self.user_id,
            "session_id": self.session_id,
            "context": self.context,
            "extra": self.extra,
            "exception": str(self.exception) if self.exception else None,
            "traceback": self.traceback,
            "duration": self.duration,
            "memory_usage": self.memory_usage
        }
    
    def to_json(self) -> str:
        """转换为JSON格式"""
        return json.dumps(self.to_dict(), ensure_ascii=False, default=str)


class LogFilter:
    """日志过滤器"""
    
    def __init__(self, 
                 levels: Optional[List[LogLevel]] = None,
                 layers: Optional[List[LayerType]] = None,
                 components: Optional[List[ComponentType]] = None,
                 keywords: Optional[List[str]] = None,
                 exclude_keywords: Optional[List[str]] = None):
        self.levels = levels or []
        self.layers = layers or []
        self.components = components or []
        self.keywords = keywords or []
        self.exclude_keywords = exclude_keywords or []
    
    def should_log(self, record: LogRecord) -> bool:
        """判断是否应该记录此日志"""
        
        # 级别过滤
        if self.levels and record.level not in self.levels:
            return False
        
        # 层级过滤
        if self.layers and record.layer not in self.layers:
            return False
        
        # 组件过滤
        if self.components and record.component not in self.components:
            return False
        
        # 关键词过滤
        if self.keywords:
            if not any(keyword.lower() in record.message.lower() for keyword in self.keywords):
                return False
        
        # 排除关键词过滤
        if self.exclude_keywords:
            if any(keyword.lower() in record.message.lower() for keyword in self.exclude_keywords):
                return False
        
        return True


class SensitiveDataFilter:
    """敏感数据过滤器"""
    
    # 敏感关键词模式
    SENSITIVE_PATTERNS = [
        'password', 'pwd', 'secret', 'key', 'token', 'auth',
        'credential', 'private', 'confidential', 'sensitive',
        'api_key', 'access_key', 'secret_key', 'private_key',
        'session_id', 'cookie', 'authorization'
    ]
    
    # 敏感数据替换标记
    MASK_PLACEHOLDER = "***MASKED***"
    
    @classmethod
    def filter_sensitive_data(cls, data: Union[str, Dict[str, Any]]) -> Union[str, Dict[str, Any]]:
        """过滤敏感数据"""
        
        if isinstance(data, str):
            return cls._filter_string(data)
        elif isinstance(data, dict):
            return cls._filter_dict(data)
        else:
            return data
    
    @classmethod
    def _filter_string(cls, text: str) -> str:
        """过滤字符串中的敏感信息"""
        # 简单的敏感信息检测和替换
        lower_text = text.lower()
        
        for pattern in cls.SENSITIVE_PATTERNS:
            if pattern in lower_text:
                # 如果包含敏感关键词，进行部分遮蔽
                if len(text) > 10:
                    # 保留前3位和后3位，中间用***代替
                    return text[:3] + cls.MASK_PLACEHOLDER + text[-3:]
                else:
                    return cls.MASK_PLACEHOLDER
        
        return text
    
    @classmethod
    def _filter_dict(cls, data: Dict[str, Any]) -> Dict[str, Any]:
        """过滤字典中的敏感信息"""
        filtered = {}
        
        for key, value in data.items():
            lower_key = key.lower()
            
            # 检查键名是否为敏感字段
            is_sensitive = any(pattern in lower_key for pattern in cls.SENSITIVE_PATTERNS)
            
            if is_sensitive:
                filtered[key] = cls.MASK_PLACEHOLDER
            elif isinstance(value, dict):
                filtered[key] = cls._filter_dict(value)
            elif isinstance(value, str):
                filtered[key] = cls._filter_string(value)
            else:
                filtered[key] = value
        
        return filtered


class LogSampler:
    """日志采样器"""
    
    def __init__(self, sample_rate: float = 1.0):
        self.sample_rate = sample_rate
        self.counter = 0
        self.lock = threading.Lock()
    
    def should_sample(self, record: LogRecord) -> bool:
        """判断是否应该采样此日志"""
        
        # 对于错误级别以上的日志，总是记录
        if record.level in [LogLevel.ERROR, LogLevel.CRITICAL]:
            return True
        
        # 基于采样率的随机采样
        with self.lock:
            self.counter += 1
            return (self.counter * self.sample_rate) % 1.0 < self.sample_rate


class AsyncLogHandler:
    """异步日志处理器"""
    
    def __init__(self, max_queue_size: int = 10000, batch_size: int = 100):
        self.max_queue_size = max_queue_size
        self.batch_size = batch_size
        self.log_queue = queue.Queue(maxsize=max_queue_size)
        self.is_running = False
        self.worker_thread = None
        self.handlers: List[Callable[[List[LogRecord]], None]] = []
    
    def add_handler(self, handler: Callable[[List[LogRecord]], None]):
        """添加日志处理器"""
        self.handlers.append(handler)
    
    def start(self):
        """启动异步处理"""
        if not self.is_running:
            self.is_running = True
            self.worker_thread = threading.Thread(target=self._process_logs, daemon=True)
            self.worker_thread.start()
    
    def stop(self):
        """停止异步处理"""
        self.is_running = False
        if self.worker_thread:
            self.worker_thread.join(timeout=5)
    
    def enqueue(self, record: LogRecord):
        """将日志记录加入队列"""
        try:
            self.log_queue.put_nowait(record)
        except queue.Full:
            # 队列满时，丢弃最老的记录
            try:
                self.log_queue.get_nowait()
                self.log_queue.put_nowait(record)
            except queue.Empty:
                pass
    
    def _process_logs(self):
        """处理日志记录"""
        batch = []
        
        while self.is_running:
            try:
                # 尝试获取日志记录
                record = self.log_queue.get(timeout=1.0)
                batch.append(record)
                
                # 批量处理
                if len(batch) >= self.batch_size:
                    self._flush_batch(batch)
                    batch.clear()
                    
            except queue.Empty:
                # 处理剩余的批次
                if batch:
                    self._flush_batch(batch)
                    batch.clear()
            except Exception as e:
                # 处理异常，避免崩溃
                print(f"Error in log processing: {e}")
        
        # 停止时处理剩余日志
        if batch:
            self._flush_batch(batch)
    
    def _flush_batch(self, batch: List[LogRecord]):
        """刷新批次到所有处理器"""
        for handler in self.handlers:
            try:
                handler(batch)
            except Exception as e:
                print(f"Error in log handler: {e}")


class FileLogHandler:
    """文件日志处理器"""
    
    def __init__(self, log_dir: Path, max_file_size: int = 100*1024*1024, backup_count: int = 5):
        self.log_dir = Path(log_dir)
        self.max_file_size = max_file_size
        self.backup_count = backup_count
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        # 文件句柄缓存
        self._file_handles: Dict[str, Any] = {}
        self.executor = ThreadPoolExecutor(max_workers=2)
    
    def __call__(self, batch: List[LogRecord]):
        """处理日志批次"""
        # 按层和组件分组
        grouped_logs = self._group_logs_by_target(batch)
        
        for target, logs in grouped_logs.items():
            self._write_logs_to_file(target, logs)
    
    def _group_logs_by_target(self, batch: List[LogRecord]) -> Dict[str, List[LogRecord]]:
        """按目标文件分组日志"""
        grouped = {}
        
        for record in batch:
            # 生成文件名：layer_component_date.log
            date_str = record.timestamp.strftime("%Y%m%d")
            filename = f"{record.layer.value}_{record.component.value}_{date_str}.log"
            
            if filename not in grouped:
                grouped[filename] = []
            grouped[filename].append(record)
        
        return grouped
    
    def _write_logs_to_file(self, filename: str, logs: List[LogRecord]):
        """写入日志到文件"""
        file_path = self.log_dir / filename
        
        try:
            with open(file_path, 'a', encoding='utf-8') as f:
                for record in logs:
                    # JSON格式输出
                    f.write(record.to_json() + '\n')
        except Exception as e:
            print(f"Error writing to log file {filename}: {e}")
    
    def cleanup(self):
        """清理资源"""
        self.executor.shutdown(wait=True)


class LayeredLogManager:
    """分层日志管理器 - 核心管理类"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.is_initialized = False
        
        # 日志组件
        self.filters: List[LogFilter] = []
        self.sampler = LogSampler(config.get('sample_rate', 1.0))
        self.sensitive_filter = SensitiveDataFilter()
        self.async_handler = AsyncLogHandler(
            max_queue_size=config.get('queue_size', 10000),
            batch_size=config.get('batch_size', 100)
        )
        
        # 日志输出处理器
        self.file_handler = FileLogHandler(
            log_dir=Path(config.get('log_dir', 'logs')),
            max_file_size=config.get('max_file_size', 100*1024*1024),
            backup_count=config.get('backup_count', 5)
        )
        
        # 性能指标
        self.metrics = {
            'total_logs': 0,
            'filtered_logs': 0,
            'sampled_logs': 0,
            'error_logs': 0,
            'last_log_time': None
        }
        
        # 线程安全锁
        self.lock = threading.Lock()
    
    def initialize(self) -> bool:
        """初始化日志管理器"""
        try:
            # 配置Loguru (如果可用)
            if LOGURU_AVAILABLE:
                self._configure_loguru()
            
            # 配置Structlog (如果可用)
            if STRUCTLOG_AVAILABLE:
                self._configure_structlog()
            
            # 添加文件处理器
            self.async_handler.add_handler(self.file_handler)
            
            # 启动异步处理
            self.async_handler.start()
            
            self.is_initialized = True
            return True
            
        except Exception as e:
            print(f"Failed to initialize LayeredLogManager: {e}")
            return False
    
    def _configure_loguru(self):
        """配置Loguru"""
        if not loguru_logger:
            return
        
        # 移除默认处理器
        loguru_logger.remove()
        
        # 添加彩色控制台输出（开发环境）
        if self.config.get('console_output', True):
            loguru_logger.add(
                sys.stdout,
                format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
                       "<level>{level: <8}</level> | "
                       "<cyan>{extra[layer]}</cyan>.<cyan>{extra[component]}</cyan> | "
                       "<level>{message}</level>",
                level=self.config.get('console_level', 'INFO'),
                colorize=True,
                enqueue=True
            )
        
        # 添加文件输出
        log_file = Path(self.config.get('log_dir', 'logs')) / 'system.log'
        loguru_logger.add(
            str(log_file),
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {extra[layer]}.{extra[component]} | {message}",
            level=self.config.get('file_level', 'DEBUG'),
            rotation=self.config.get('rotation', '100 MB'),
            retention=self.config.get('retention', '30 days'),
            compression="gz",
            enqueue=True,
            encoding='utf-8'
        )
    
    def _configure_structlog(self):
        """配置Structlog"""
        if not structlog:
            return
        
        structlog.configure(
            processors=[
                structlog.stdlib.filter_by_level,
                structlog.stdlib.add_logger_name,
                structlog.stdlib.add_log_level,
                structlog.stdlib.PositionalArgumentsFormatter(),
                structlog.processors.TimeStamper(fmt="iso"),
                structlog.processors.StackInfoRenderer(),
                structlog.processors.format_exc_info,
                structlog.processors.UnicodeDecoder(),
                structlog.processors.JSONRenderer()
            ],
            context_class=dict,
            logger_factory=structlog.stdlib.LoggerFactory(),
            wrapper_class=structlog.stdlib.BoundLogger,
            cache_logger_on_first_use=True
        )
    
    def log(self, 
            level: LogLevel,
            message: str,
            layer: LayerType,
            component: ComponentType,
            **kwargs) -> bool:
        """记录日志"""
        
        if not self.is_initialized:
            return False
        
        # 创建日志记录
        record = LogRecord(
            timestamp=datetime.now(),
            level=level,
            layer=layer,
            component=component,
            message=message,
            **kwargs
        )
        
        # 更新指标
        with self.lock:
            self.metrics['total_logs'] += 1
            self.metrics['last_log_time'] = record.timestamp
            
            if level in [LogLevel.ERROR, LogLevel.CRITICAL]:
                self.metrics['error_logs'] += 1
        
        # 应用过滤器
        for filter_obj in self.filters:
            if not filter_obj.should_log(record):
                with self.lock:
                    self.metrics['filtered_logs'] += 1
                return False
        
        # 应用采样
        if not self.sampler.should_sample(record):
            with self.lock:
                self.metrics['sampled_logs'] += 1
            return False
        
        # 过滤敏感数据
        record.message = self.sensitive_filter.filter_sensitive_data(record.message)
        record.context = self.sensitive_filter.filter_sensitive_data(record.context)
        record.extra = self.sensitive_filter.filter_sensitive_data(record.extra)
        
        # 异步处理
        self.async_handler.enqueue(record)
        
        # 同时发送到Loguru (如果可用)
        if LOGURU_AVAILABLE and loguru_logger:
            loguru_logger.bind(layer=layer.value, component=component.value).log(
                level.value, message, **kwargs
            )
        
        return True
    
    def add_filter(self, filter_obj: LogFilter):
        """添加日志过滤器"""
        self.filters.append(filter_obj)
    
    def remove_filter(self, filter_obj: LogFilter):
        """移除日志过滤器"""
        if filter_obj in self.filters:
            self.filters.remove(filter_obj)
    
    def get_metrics(self) -> Dict[str, Any]:
        """获取性能指标"""
        with self.lock:
            return self.metrics.copy()
    
    def cleanup(self):
        """清理资源"""
        self.async_handler.stop()
        self.file_handler.cleanup()


# 全局日志管理器实例
_log_manager: Optional[LayeredLogManager] = None
_default_config = {
    'log_dir': 'logs',
    'console_output': True,
    'console_level': 'INFO',
    'file_level': 'DEBUG',
    'sample_rate': 1.0,
    'queue_size': 10000,
    'batch_size': 100,
    'max_file_size': 100*1024*1024,
    'backup_count': 5,
    'rotation': '100 MB',
    'retention': '30 days'
}


def initialize_logging(config: Optional[Dict[str, Any]] = None) -> bool:
    """初始化全局日志系统"""
    global _log_manager
    
    if _log_manager is None:
        final_config = _default_config.copy()
        if config:
            final_config.update(config)
        
        _log_manager = LayeredLogManager(final_config)
        return _log_manager.initialize()
    
    return True


def get_log_manager() -> Optional[LayeredLogManager]:
    """获取全局日志管理器"""
    return _log_manager


# 便捷日志函数
def log_trace(message: str, layer: LayerType, component: ComponentType, **kwargs):
    """记录TRACE级别日志"""
    if _log_manager:
        _log_manager.log(LogLevel.TRACE, message, layer, component, **kwargs)


def log_debug(message: str, layer: LayerType, component: ComponentType, **kwargs):
    """记录DEBUG级别日志"""
    if _log_manager:
        _log_manager.log(LogLevel.DEBUG, message, layer, component, **kwargs)


def log_info(message: str, layer: LayerType, component: ComponentType, **kwargs):
    """记录INFO级别日志"""
    if _log_manager:
        _log_manager.log(LogLevel.INFO, message, layer, component, **kwargs)


def log_warning(message: str, layer: LayerType, component: ComponentType, **kwargs):
    """记录WARNING级别日志"""
    if _log_manager:
        _log_manager.log(LogLevel.WARNING, message, layer, component, **kwargs)


def log_error(message: str, layer: LayerType, component: ComponentType, exception: Optional[Exception] = None, **kwargs):
    """记录ERROR级别日志"""
    if _log_manager:
        if exception:
            kwargs['exception'] = exception
            kwargs['traceback'] = traceback.format_exc()
        _log_manager.log(LogLevel.ERROR, message, layer, component, **kwargs)


def log_critical(message: str, layer: LayerType, component: ComponentType, exception: Optional[Exception] = None, **kwargs):
    """记录CRITICAL级别日志"""
    if _log_manager:
        if exception:
            kwargs['exception'] = exception
            kwargs['traceback'] = traceback.format_exc()
        _log_manager.log(LogLevel.CRITICAL, message, layer, component, **kwargs)