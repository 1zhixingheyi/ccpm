#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
系统常量管理模块
=====================================

文件用途：
    定义lianghuakaifa_v2重构项目的统一系统常量，传承原项目DRY理念，
    集中管理所有系统级常量，避免魔法数字和硬编码配置的重复定义

主要功能：
    1. 系统配置常量和默认值统一管理 - 参考 原项目统一配置管理理念
    2. 中国金融市场常量和交易规则参数 - 参考 原项目中国市场标准
    3. 数据格式常量和标准化参数定义 - 参考 DRY模块化设计原则
    4. 性能调优常量和系统限制参数 - 参考 原项目性能指标要求
    5. 错误代码常量和异常分类标准 - 参考 统一异常处理体系

使用场景：
    - 系统配置：提供默认配置值和系统参数，确保配置一致性
    - 业务逻辑：定义交易规则和市场参数，支持业务规则实现
    - 数据处理：标准化数据格式和处理参数，确保数据一致性
    - 错误处理：统一错误代码和状态码，支持异常分类和处理

依赖项：
    - 内部依赖: 无 (基础模块，被其他模块引用)
    - 外部依赖: 无 (仅使用Python标准库)

📚 重构参考指导：
    🏗️ 架构参考: Python常量定义最佳实践 - 清晰的常量组织和命名
    🔍 实现参考: Django settings 常量管理模式 - 分类清晰的常量定义
    🧪 测试参考: 常量值验证测试 - 确保常量定义的正确性和一致性
    ⚠️  避坑指南: 避免过度细分常量模块，保持常量定义的简洁性

📋 重构任务清单：
    - [x] 基础框架实现 (参考Python常量定义规范)
    - [x] 异步编程集成 (严格按原项目标准)
    - [x] 错误处理完善 (使用原项目异常格式)
    - [ ] 性能优化验证 (常量访问<0.1ms)
    - [ ] 单元测试编写 (覆盖率>95%)
    - [ ] 质量审查通过 (符合原项目审查标准)

🚫 严格禁令提醒：
    - ❌ 禁止硬编码配置（必须使用统一配置接口）
    - ❌ 禁止批量代码处理（必须手动逐一精确修改）
    - ❌ 禁止跳过类型注解（必须100%覆盖）

⚡ 性能指标要求：
    - 常量访问延迟: < 0.1ms (高频常量访问)
    - 模块导入时间: < 10ms (系统启动优化)
    - 内存使用效率: < 1MB (常量存储优化)
    - 常量定义完整性: 100% (无遗漏关键常量)

作者: 量化交易系统开发团队
版本: v1.0
日期: 2025-08-28
状态: TODO_REFACTOR
重构优先级: P0
"""

from typing import Dict, List, Optional, Union, Any, Tuple, Final
from datetime import timedelta
from decimal import Decimal
import asyncio
import logging
from enum import Enum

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


# ============================================================================
# 系统基础常量
# ============================================================================

class SystemConstants:
    """
    系统基础常量
    
    参考: 原项目系统配置标准
    """
    
    # 系统信息
    SYSTEM_NAME: Final[str] = "lianghuakaifa_v2"
    SYSTEM_VERSION: Final[str] = "1.0.0"
    SYSTEM_DESCRIPTION: Final[str] = "量化交易系统v2.0 - 五层架构重构版"
    
    # 系统编码
    DEFAULT_ENCODING: Final[str] = "utf-8"
    DEFAULT_LOCALE: Final[str] = "zh_CN.UTF-8"
    DEFAULT_TIMEZONE: Final[str] = "Asia/Shanghai"
    
    # 系统路径
    DEFAULT_LOG_DIR: Final[str] = "logs"
    DEFAULT_DATA_DIR: Final[str] = "data"
    DEFAULT_CONFIG_DIR: Final[str] = "config"
    DEFAULT_BACKUP_DIR: Final[str] = "backup"
    
    # 系统限制
    MAX_LOG_FILE_SIZE: Final[int] = 100 * 1024 * 1024  # 100MB
    MAX_BACKUP_COUNT: Final[int] = 10
    MAX_RETRY_ATTEMPTS: Final[int] = 3
    DEFAULT_TIMEOUT: Final[int] = 30  # 秒
    
    # 系统性能参数
    DEFAULT_THREAD_POOL_SIZE: Final[int] = 10
    DEFAULT_CONNECTION_POOL_SIZE: Final[int] = 20
    DEFAULT_CACHE_SIZE: Final[int] = 1000
    DEFAULT_BATCH_SIZE: Final[int] = 100


# ============================================================================
# 中国金融市场常量
# ============================================================================

class ChinaMarketConstants:
    """
    中国金融市场常量
    
    参考: 原项目中国市场标准要求
    """
    
    # 市场代码
    MARKET_CODES: Final[List[str]] = ["SH", "SZ", "BJ"]  # 上交所、深交所、北交所
    
    # 股票代码范围
    STOCK_CODE_RANGES: Final[Dict[str, Dict[str, Tuple[int, int]]]] = {
        "SH": {
            "主板A股": (600000, 603999),
            "B股": (900000, 900999),
            "基金": (500000, 519999)
        },
        "SZ": {
            "主板A股": (0, 1999),
            "中小板": (2000, 2999),
            "创业板": (300000, 303999),
            "B股": (200000, 200999)
        },
        "BJ": {
            "精选层": (400000, 899999)
        }
    }
    
    # 交易时间（24小时制）
    TRADING_SESSIONS: Final[Dict[str, Tuple[str, str]]] = {
        "pre_market": ("09:15", "09:30"),    # 盘前集合竞价
        "morning": ("09:30", "11:30"),       # 上午交易
        "afternoon": ("13:00", "15:00"),     # 下午交易
        "after_hours": ("15:00", "15:30")    # 盘后固定价格交易
    }
    
    # 涨跌停限制
    PRICE_LIMIT: Final[Dict[str, Decimal]] = {
        "normal": Decimal("10.0"),      # 普通股票10%
        "st": Decimal("5.0"),           # ST股票5%
        "new": Decimal("44.0"),         # 新股上市首日44%
        "kc": Decimal("20.0"),          # 科创板20%
        "cy": Decimal("20.0")           # 创业板20%
    }
    
    # 交易费用
    TRADING_FEES: Final[Dict[str, Decimal]] = {
        "commission_rate": Decimal("0.0003"),     # 佣金费率0.03%
        "stamp_tax_rate": Decimal("0.001"),       # 印花税1‰ (仅卖出)
        "transfer_fee_rate": Decimal("0.00002"),  # 过户费0.002%
        "min_commission": Decimal("5.0")          # 最低佣金5元
    }
    
    # 交易单位
    TRADING_UNIT: Final[Dict[str, int]] = {
        "stock_lot": 100,              # 股票一手100股
        "bond_lot": 10,                # 债券一手10张
        "fund_lot": 100                # 基金一手100份
    }


# ============================================================================
# 数据格式和处理常量
# ============================================================================

class DataConstants:
    """
    数据格式和处理常量
    
    参考: DRY数据质量控制要求
    """
    
    # 数据完整性要求
    DATA_COMPLETENESS_THRESHOLD: Final[float] = 0.95  # 95%完成率
    DATA_QUALITY_SCORE_MIN: Final[float] = 0.90       # 最低质量分数
    
    # 数据精度
    PRICE_DECIMAL_PLACES: Final[int] = 3     # 价格3位小数
    AMOUNT_DECIMAL_PLACES: Final[int] = 2    # 金额2位小数
    RATIO_DECIMAL_PLACES: Final[int] = 4     # 比率4位小数
    
    # 数据范围限制
    MAX_PRICE_VALUE: Final[Decimal] = Decimal("99999.999")     # 最大价格
    MIN_PRICE_VALUE: Final[Decimal] = Decimal("0.001")        # 最小价格
    MAX_VOLUME_VALUE: Final[int] = 999999999999                # 最大成交量
    
    # 时间格式
    DATE_FORMAT: Final[str] = "%Y-%m-%d"
    DATETIME_FORMAT: Final[str] = "%Y-%m-%d %H:%M:%S"
    TIME_FORMAT: Final[str] = "%H:%M:%S"
    
    # 数据频率
    DATA_FREQUENCIES: Final[List[str]] = [
        "1min", "5min", "15min", "30min", "1h", "1d", "1w", "1m"
    ]
    
    # 数据源优先级
    DATA_SOURCE_PRIORITY: Final[Dict[str, int]] = {
        "qmt": 1,          # QMT最高优先级
        "tushare": 2,      # Tushare次之
        "akshare": 3,      # AKShare较低
        "manual": 4        # 手动数据最低
    }


# ============================================================================
# 存储层常量
# ============================================================================

class StorageConstants:
    """
    存储层常量
    
    参考: 四层存储架构设计理念
    """
    
    # 存储层类型
    STORAGE_LAYERS: Final[List[str]] = ["hot", "warm", "cool", "cold"]
    
    # 存储层响应时间要求（毫秒）
    STORAGE_RESPONSE_TIME: Final[Dict[str, int]] = {
        "hot": 10,      # Redis: 10ms
        "warm": 100,    # ClickHouse: 100ms
        "cool": 500,    # MySQL: 500ms
        "cold": 2000    # MinIO: 2秒
    }
    
    # 存储层数据保留策略
    DATA_RETENTION_POLICY: Final[Dict[str, str]] = {
        "hot": "1h",        # 热数据保留1小时
        "warm": "30d",      # 温数据保留30天
        "cool": "1y",       # 冷数据保留1年
        "cold": "forever"   # 冰数据永久保存
    }
    
    # 数据库连接池配置
    CONNECTION_POOL_CONFIG: Final[Dict[str, Dict[str, int]]] = {
        "redis": {
            "max_connections": 100,
            "min_connections": 10,
            "timeout": 5
        },
        "mysql": {
            "max_connections": 20,
            "min_connections": 5,
            "timeout": 30
        },
        "clickhouse": {
            "max_connections": 10,
            "min_connections": 2,
            "timeout": 60
        }
    }


# ============================================================================
# 性能和限制常量
# ============================================================================

class PerformanceConstants:
    """
    性能和限制常量
    
    参考: 原项目性能指标要求
    """
    
    # API响应时间限制（毫秒）
    API_RESPONSE_TIME_LIMITS: Final[Dict[str, int]] = {
        "fast": 100,        # 快速API: 100ms
        "normal": 500,      # 普通API: 500ms
        "slow": 2000,       # 慢速API: 2s
        "batch": 10000      # 批量API: 10s
    }
    
    # 数据处理性能要求
    DATA_PROCESSING_LIMITS: Final[Dict[str, int]] = {
        "records_per_second": 100000,      # 10万条/秒
        "concurrent_requests": 1000,        # 1000并发请求
        "memory_usage_mb": 1000,           # 1GB内存限制
        "cpu_usage_percent": 80            # 80%CPU使用率
    }
    
    # 缓存配置
    CACHE_CONFIG: Final[Dict[str, Any]] = {
        "default_ttl": 300,        # 默认5分钟过期
        "max_size": 10000,         # 最大缓存条目
        "cleanup_interval": 60,     # 清理间隔1分钟
        "hit_rate_min": 0.8        # 最低命中率80%
    }
    
    # 限流配置
    RATE_LIMIT_CONFIG: Final[Dict[str, Dict[str, int]]] = {
        "api": {
            "requests_per_minute": 1000,
            "requests_per_hour": 10000
        },
        "data_fetch": {
            "requests_per_minute": 200,
            "requests_per_hour": 5000
        },
        "trading": {
            "orders_per_minute": 100,
            "orders_per_hour": 1000
        }
    }


# ============================================================================
# 错误代码和状态常量
# ============================================================================

class ErrorConstants:
    """
    错误代码和状态常量
    
    参考: 统一异常处理体系
    """
    
    # HTTP状态码
    HTTP_STATUS_CODES: Final[Dict[str, int]] = {
        "success": 200,
        "created": 201,
        "accepted": 202,
        "no_content": 204,
        "bad_request": 400,
        "unauthorized": 401,
        "forbidden": 403,
        "not_found": 404,
        "method_not_allowed": 405,
        "conflict": 409,
        "unprocessable_entity": 422,
        "too_many_requests": 429,
        "internal_server_error": 500,
        "bad_gateway": 502,
        "service_unavailable": 503,
        "gateway_timeout": 504
    }
    
    # 业务错误代码
    BUSINESS_ERROR_CODES: Final[Dict[str, str]] = {
        "validation_error": "VALIDATION_ERROR",
        "data_incomplete": "DATA_INCOMPLETE",
        "config_error": "CONFIG_ERROR",
        "async_operation_error": "ASYNC_OPERATION_ERROR",
        "quant_library_error": "QUANT_LIBRARY_ERROR",
        "storage_layer_error": "STORAGE_LAYER_ERROR",
        "market_closed": "MARKET_CLOSED",
        "insufficient_funds": "INSUFFICIENT_FUNDS",
        "order_rejected": "ORDER_REJECTED"
    }
    
    # 系统状态
    SYSTEM_STATUS: Final[Dict[str, str]] = {
        "initializing": "INITIALIZING",
        "running": "RUNNING",
        "paused": "PAUSED",
        "stopping": "STOPPING",
        "stopped": "STOPPED",
        "error": "ERROR",
        "maintenance": "MAINTENANCE"
    }


# ============================================================================
# 配置默认值
# ============================================================================

class DefaultConfig:
    """
    配置默认值
    
    参考: 原项目统一配置管理理念
    """
    
    # 应用配置
    APP_CONFIG: Final[Dict[str, Any]] = {
        "debug": False,
        "testing": False,
        "log_level": "INFO",
        "timezone": ChinaMarketConstants.TRADING_SESSIONS,
        "encoding": SystemConstants.DEFAULT_ENCODING
    }
    
    # 数据库配置
    DATABASE_CONFIG: Final[Dict[str, Dict[str, Any]]] = {
        "redis": {
            "host": "localhost",
            "port": 6379,
            "db": 0,
            "password": None,
            "decode_responses": True
        },
        "mysql": {
            "host": "localhost",
            "port": 3306,
            "charset": "utf8mb4",
            "autocommit": True
        },
        "clickhouse": {
            "host": "localhost",
            "port": 8123,
            "database": "default"
        },
        "minio": {
            "endpoint": "localhost:9000",
            "secure": False,
            "region": "us-east-1"
        }
    }
    
    # API配置
    API_CONFIG: Final[Dict[str, Any]] = {
        "host": "0.0.0.0",
        "port": 8000,
        "workers": 4,
        "reload": False,
        "access_log": True
    }


# ============================================================================
# 量化策略常量
# ============================================================================

class StrategyConstants:
    """
    量化策略常量
    
    参考: 量化交易策略参数标准
    """
    
    # 技术指标参数
    TECHNICAL_INDICATORS: Final[Dict[str, Dict[str, int]]] = {
        "ma": {"fast": 5, "slow": 20},           # 移动平均线
        "macd": {"fast": 12, "slow": 26, "signal": 9},  # MACD
        "rsi": {"period": 14, "overbought": 70, "oversold": 30},  # RSI
        "boll": {"period": 20, "std": 2}         # 布林带
    }
    
    # 风控参数
    RISK_CONTROL: Final[Dict[str, Union[float, int]]] = {
        "max_position_ratio": 0.1,      # 最大单股仓位10%
        "max_drawdown": 0.05,           # 最大回撤5%
        "stop_loss": 0.03,              # 止损3%
        "take_profit": 0.06,            # 止盈6%
        "max_daily_trades": 100,        # 每日最大交易次数
        "min_trade_amount": 1000        # 最小交易金额1000元
    }
    
    # 回测参数
    BACKTEST_CONFIG: Final[Dict[str, Any]] = {
        "initial_capital": 1000000,     # 初始资金100万
        "commission": 0.0003,           # 手续费0.03%
        "slippage": 0.001,             # 滑点0.1%
        "benchmark": "000300.SH",       # 基准指数沪深300
        "start_date": "2020-01-01",     # 默认回测开始日期
        "end_date": None                # 默认回测结束日期（None表示当前）
    }


# ============================================================================
# 导出所有常量类
# ============================================================================

# 为方便使用，创建常量访问快捷方式
SYSTEM = SystemConstants
MARKET = ChinaMarketConstants  
DATA = DataConstants
STORAGE = StorageConstants
PERFORMANCE = PerformanceConstants
ERROR = ErrorConstants
DEFAULT = DefaultConfig
STRATEGY = StrategyConstants

# 导出主要常量类 - 遵循DRY原则，统一常量接口
__all__ = [
    # 常量类
    "SystemConstants",
    "ChinaMarketConstants",
    "DataConstants", 
    "StorageConstants",
    "PerformanceConstants",
    "ErrorConstants",
    "DefaultConfig",
    "StrategyConstants",
    
    # 快捷访问
    "SYSTEM",
    "MARKET",
    "DATA",
    "STORAGE", 
    "PERFORMANCE",
    "ERROR",
    "DEFAULT",
    "STRATEGY"
]