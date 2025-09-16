#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: configuration_manager.py
Author: lianghuakaifa_v2 配置统一系统
Created: 2025-09-01
Version: v2.0

Description:
    统一配置适配器 - 五层架构配置管理中心
    
    核心功能:
    - 存储层配置管理 (HOT/WARM/COOL/COLD)
    - Service层配置管理 (市场数据/风险/策略/监控)
    - Gateway层配置管理 (API网关/认证/负载均衡)
    - 环境变量和统一配置管理器集成
    - 异步和同步配置获取支持
    
设计原则:
    - 单一配置入口，避免配置分散
    - 清洁架构，移除向后兼容别名
    - 基于五层架构的配置分组
    - 统一的错误处理和日志记录
"""

import asyncio
import os
import re
import yaml
from typing import Dict, Any, Optional
from pathlib import Path
import sys
import logging

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

logger = logging.getLogger(__name__)

# 使用内置配置管理，无需外部YAML加载器

class UnifiedConfigAdapter:
    """五层架构统一配置适配器"""
    
    def __init__(self):
        self._config_manager = None
        self._cache = {}
        self._yaml_cache = {}
        self._schemas_path = Path(__file__).parent / "schemas"
        logger.info("初始化五层架构统一配置适配器(YAML+环境变量混合模式)")
    

    # ================ YAML配置加载 ================
    
    def _substitute_env_vars(self, obj: Any) -> Any:
        """递归替换环境变量 ${VAR:-default}"""
        if isinstance(obj, str):
            def replace_env_var(match):
                var_expr = match.group(1)
                if ':-' in var_expr:
                    var_name, default_value = var_expr.split(':-', 1)
                    return os.getenv(var_name.strip(), default_value.strip())
                else:
                    return os.getenv(var_expr.strip(), '')
            
            pattern = r'\$\{([^}]+)\}'
            return re.sub(pattern, replace_env_var, obj)
        elif isinstance(obj, dict):
            return {k: self._substitute_env_vars(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._substitute_env_vars(item) for item in obj]
        else:
            return obj
    
    def _load_yaml_config(self, schema_name: str) -> Dict[str, Any]:
        """加载YAML配置文件并应用环境变量替换"""
        cache_key = f"yaml_{schema_name}"
        if cache_key in self._yaml_cache:
            return self._yaml_cache[cache_key]
        
        yaml_file = self._schemas_path / f"{schema_name}.yaml"
        if not yaml_file.exists():
            logger.warning(f"YAML配置文件不存在: {yaml_file}")
            return {}
        
        try:
            with open(yaml_file, 'r', encoding='utf-8') as f:
                raw_config = yaml.safe_load(f)
            
            # 应用环境变量替换
            config = self._substitute_env_vars(raw_config) if raw_config else {}
            
            # 缓存结果
            self._yaml_cache[cache_key] = config
            logger.debug(f"成功加载YAML配置: {schema_name}")
            return config
            
        except Exception as e:
            logger.error(f"加载YAML配置失败 {schema_name}: {e}")
            return {}
    
    # ================ 存储层配置 (L_STORAGE) ================
    
    def _get_storage_env_fallback_config(self, storage_type: str) -> Dict[str, Any]:
        """存储层环境变量回退配置"""
        if storage_type == "redis":
            return {
                "host": os.getenv("REDIS_HOST", "localhost"),
                "port": int(os.getenv("REDIS_PORT", "6379")),
                "db": int(os.getenv("REDIS_DB", "0")),
                "password": os.getenv("REDIS_PASSWORD") or None,
                "pool_size": int(os.getenv("REDIS_POOL_SIZE", "100")),
                "connection_timeout": int(os.getenv("REDIS_CONNECTION_TIMEOUT", "5")),
                "socket_timeout": int(os.getenv("REDIS_SOCKET_TIMEOUT", "5"))
            }
        elif storage_type == "mysql":
            return {
                "host": os.getenv("MYSQL_HOST", "localhost"),
                "port": int(os.getenv("MYSQL_PORT", "3306")),
                "user": os.getenv("MYSQL_USER", "root"),
                "password": os.getenv("MYSQL_PASSWORD", "860721"),  # 修正默认密码
                "database": os.getenv("MYSQL_DATABASE", "lianghua_mysql"),
                "charset": os.getenv("MYSQL_CHARSET", "utf8mb4"),
                "pool_size": int(os.getenv("MYSQL_POOL_SIZE", "20")),
                "connection_timeout": int(os.getenv("MYSQL_CONNECTION_TIMEOUT", "15"))
            }
        elif storage_type == "clickhouse":
            return {
                "host": os.getenv("CLICKHOUSE_HOST", "127.0.0.1"),  # 统一使用127.0.0.1，支持WSL镜像网络+端口转发
                "port": int(os.getenv("CLICKHOUSE_PORT", "8123")),  # HTTP端口
                "tcp_port": int(os.getenv("CLICKHOUSE_TCP_PORT", "9000")),  # TCP端口 (推荐使用)
                "user": os.getenv("CLICKHOUSE_USER", "default"),
                "password": os.getenv("CLICKHOUSE_PASSWORD", "860721"),
                "database": os.getenv("CLICKHOUSE_DATABASE", "lianghua_clickhouse"),
                "pool_size": int(os.getenv("CLICKHOUSE_POOL_SIZE", "50")),
                "connection_timeout": int(os.getenv("CLICKHOUSE_CONNECTION_TIMEOUT", "10")),
                "compression": os.getenv("CLICKHOUSE_COMPRESSION", "true").lower() == "true",
                # 连接策略配置
                "protocol": os.getenv("CLICKHOUSE_PROTOCOL", "tcp"),  # 默认使用TCP协议 (tcp/http)
                "use_ssl": os.getenv("CLICKHOUSE_USE_SSL", "false").lower() == "true",
                "auth_method": os.getenv("CLICKHOUSE_AUTH_METHOD", "basic"),  # basic/headers
                # WSL网络兼容性配置
                "enable_portproxy": os.getenv("CLICKHOUSE_ENABLE_PORTPROXY", "auto"),  # auto/true/false
                "fallback_ips": os.getenv("CLICKHOUSE_FALLBACK_IPS", "").split(",") if os.getenv("CLICKHOUSE_FALLBACK_IPS") else []
            }
        elif storage_type == "minio":
            return {
                "host": os.getenv("MINIO_HOST", "localhost"),
                "port": int(os.getenv("MINIO_PORT", "9001")),  # MinIO实际API端口(修正)
                "console_port": int(os.getenv("MINIO_CONSOLE_PORT", "9002")),  # Web管理端口
                "access_key": os.getenv("MINIO_ACCESS_KEY", "lianghua_minio"),
                "secret_key": os.getenv("MINIO_SECRET_KEY", "liuyan860721"),
                "bucket": os.getenv("MINIO_BUCKET", "lianghua-minio"),
                "secure": os.getenv("MINIO_SECURE", "false").lower() == "true",
                "region": os.getenv("MINIO_REGION", "us-east-1")
            }
        else:
            return {}

    def get_redis_config(self) -> Dict[str, Any]:
        """获取Redis配置 (HOT层)"""
        cache_key = "redis_config"
        if cache_key in self._cache:
            return self._cache[cache_key]
        
        # 优先使用YAML配置（已包含环境变量替换）
        storage_config = self._load_yaml_config("storage")
        if storage_config and "redis" in storage_config:
            config = storage_config["redis"]
            self._cache[cache_key] = config
            logger.info("获取Redis配置成功(YAML+环境变量)")
            return config
        
        # 回退到纯环境变量配置
        config = self._get_storage_env_fallback_config("redis")
        self._cache[cache_key] = config
        logger.info("获取Redis配置成功(环境变量回退)")
        return config

    def get_mysql_config(self) -> Dict[str, Any]:
        """获取MySQL配置 (COOL层)"""
        cache_key = "mysql_config"
        if cache_key in self._cache:
            return self._cache[cache_key]
        
        # 优先使用YAML配置（已包含环境变量替换）
        storage_config = self._load_yaml_config("storage")
        if storage_config and "mysql" in storage_config:
            config = storage_config["mysql"]
            self._cache[cache_key] = config
            logger.info("获取MySQL配置成功(YAML+环境变量)")
            return config
        
        # 回退到纯环境变量配置
        config = self._get_storage_env_fallback_config("mysql")
        self._cache[cache_key] = config
        logger.info("获取MySQL配置成功(环境变量回退)")
        return config

    def get_clickhouse_config(self) -> Dict[str, Any]:
        """获取ClickHouse配置 (WARM层，TCP优先)"""
        cache_key = "clickhouse_config"
        if cache_key in self._cache:
            return self._cache[cache_key]

        # 优先使用YAML配置（已包含环境变量替换）
        storage_config = self._load_yaml_config("storage")
        if storage_config and "clickhouse" in storage_config:
            config = storage_config["clickhouse"]
            self._cache[cache_key] = config
            logger.info("获取ClickHouse配置成功(YAML+环境变量，TCP优先)")
            return config

        # 回退到纯环境变量配置
        config = self._get_storage_env_fallback_config("clickhouse")
        self._cache[cache_key] = config
        logger.info("获取ClickHouse配置成功(环境变量回退，TCP优先)")
        return config

    def get_minio_config(self) -> Dict[str, Any]:
        """获取MinIO配置 (COLD层)"""
        cache_key = "minio_config"
        if cache_key in self._cache:
            return self._cache[cache_key]

        # 优先使用YAML配置（已包含环境变量替换）
        storage_config = self._load_yaml_config("storage")
        if storage_config and "minio" in storage_config:
            config = storage_config["minio"]
            self._cache[cache_key] = config
            logger.info("获取MinIO配置成功(YAML+环境变量)")
            return config

        # 回退到纯环境变量配置
        config = self._get_storage_env_fallback_config("minio")
        self._cache[cache_key] = config
        logger.info("获取MinIO配置成功(环境变量回退)")
        return config

    # ================ Service层配置 (L_SERVICE) ================

    def _get_service_env_fallback_config(self, service_type: str) -> Dict[str, Any]:
        """Service层环境变量回退配置"""
        if service_type == "market_data":
            return {
                "akshare_timeout": int(os.getenv("AKSHARE_TIMEOUT", "30")),
                "tushare_token": os.getenv("TUSHARE_TOKEN", "your_tushare_token_here"),
                "data_quality_threshold": float(os.getenv("DATA_QUALITY_THRESHOLD", "0.95")),
                "cache_ttl": int(os.getenv("DATA_CACHE_TTL", "300")),
                "max_concurrent_requests": int(os.getenv("MAX_CONCURRENT_REQUESTS", "10"))
            }
        elif service_type == "risk_management":
            return {
                "max_position_ratio": float(os.getenv("MAX_POSITION_RATIO", "0.1")),
                "risk_limit_daily": float(os.getenv("RISK_LIMIT_DAILY", "0.02")),
                "stop_loss_pct": float(os.getenv("STOP_LOSS_PCT", "0.05")),
                "take_profit_pct": float(os.getenv("TAKE_PROFIT_PCT", "0.15")),
                "var_confidence_level": float(os.getenv("VAR_CONFIDENCE_LEVEL", "0.95"))
            }
        elif service_type == "strategy":
            return {
                "max_strategies": int(os.getenv("MAX_STRATEGIES", "5")),
                "rebalance_frequency": os.getenv("REBALANCE_FREQUENCY", "daily"),
                "min_trade_amount": float(os.getenv("MIN_TRADE_AMOUNT", "1000")),
                "commission_rate": float(os.getenv("COMMISSION_RATE", "0.0003"))
            }
        elif service_type == "monitoring":
            return {
                "alert_email": os.getenv("ALERT_EMAIL", "admin@example.com"),
                "check_interval": int(os.getenv("MONITOR_CHECK_INTERVAL", "60")),
                "max_cpu_usage": float(os.getenv("MAX_CPU_USAGE", "80")),
                "max_memory_usage": float(os.getenv("MAX_MEMORY_USAGE", "85"))
            }
        else:
            return {}

    def get_service_config(self, service_name: str = "market_data") -> Dict[str, Any]:
        """获取Service层配置"""
        cache_key = f"service_config_{service_name}"
        if cache_key in self._cache:
            return self._cache[cache_key]
        
        try:
            manager = None
            if manager and hasattr(manager, 'get_service_config'):
                config = manager.get_service_config(service_name)
                if config:
                    self._cache[cache_key] = config
                    return config
        except Exception as e:
            logger.warning(f"从统一配置获取{service_name}服务配置失败: {e}")
        
        fallback_config = self._get_service_env_fallback_config(service_name)
        self._cache[cache_key] = fallback_config
        logger.info(f"使用环境变量回退获取{service_name}服务配置")
        return fallback_config

    # ================ Gateway层配置 (L_GATEWAY) ================

    def _get_gateway_env_fallback_config(self, gateway_type: str) -> Dict[str, Any]:
        """Gateway层环境变量回退配置"""
        if gateway_type == "api_gateway":
            return {
                "host": os.getenv("API_GATEWAY_HOST", "0.0.0.0"),
                "port": int(os.getenv("API_GATEWAY_PORT", "8000")),
                "workers": int(os.getenv("API_GATEWAY_WORKERS", "4")),
                "timeout": int(os.getenv("API_GATEWAY_TIMEOUT", "30")),
                "rate_limit_per_minute": int(os.getenv("RATE_LIMIT_PER_MINUTE", "1000")),
                "cors_origins": os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
            }
        elif gateway_type == "auth":
            return {
                "jwt_secret_key": os.getenv("JWT_SECRET_KEY", "your_jwt_secret_key_change_in_production"),
                "jwt_algorithm": os.getenv("JWT_ALGORITHM", "HS256"),
                "access_token_expire_minutes": int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")),
                "refresh_token_expire_days": int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7")),
                "password_hash_rounds": int(os.getenv("PASSWORD_HASH_ROUNDS", "12"))
            }
        else:
            return {}

    def get_gateway_config(self, gateway_type: str = "api_gateway") -> Dict[str, Any]:
        """获取Gateway层配置"""
        cache_key = f"gateway_config_{gateway_type}"
        if cache_key in self._cache:
            return self._cache[cache_key]
        
        try:
            manager = None
            if manager and hasattr(manager, 'get_gateway_config'):
                config = manager.get_gateway_config(gateway_type)
                if config:
                    self._cache[cache_key] = config
                    return config
        except Exception as e:
            logger.warning(f"从统一配置获取{gateway_type}网关配置失败: {e}")
        
        fallback_config = self._get_gateway_env_fallback_config(gateway_type)
        self._cache[cache_key] = fallback_config
        logger.info(f"使用环境变量回退获取{gateway_type}网关配置")
        return fallback_config

    # ================ 数据源适配器配置 (L_ADAPTER) ================

    def _get_data_source_env_fallback_config(self, source_type: str) -> Dict[str, Any]:
        """数据源适配器环境变量回退配置"""
        if source_type == "akshare":
            return {
                "json_library": os.getenv("AKSHARE_JSON_LIB", "orjson"),  # 替代demjson，兼容Python 3.12
                "timeout": int(os.getenv("AKSHARE_TIMEOUT", "30")),
                "retry_count": int(os.getenv("AKSHARE_RETRY_COUNT", "3")),
                "encoding": os.getenv("AKSHARE_ENCODING", "utf-8"),
                "max_calls_per_minute": int(os.getenv("AKSHARE_MAX_CALLS", "1000"))
            }
        elif source_type == "tushare":
            return {
                "token": os.getenv("TUSHARE_TOKEN", ""),
                "encoding": os.getenv("TUSHARE_ENCODING", "utf-8"),
                "force_utf8": os.getenv("TUSHARE_FORCE_UTF8", "true").lower() == "true",
                "timeout": int(os.getenv("TUSHARE_TIMEOUT", "30")),
                "retry_count": int(os.getenv("TUSHARE_RETRY_COUNT", "3")),
                "max_calls_per_minute": int(os.getenv("TUSHARE_MAX_CALLS", "500"))
            }
        elif source_type == "environment":
            return {
                "PYTHONIOENCODING": os.getenv("PYTHONIOENCODING", "utf-8"),
                "PYTHONLEGACYWINDOWSUTF8MODE": os.getenv("PYTHONLEGACYWINDOWSUTF8MODE", "1"),
                "LANG": os.getenv("LANG", "zh_CN.UTF-8"),
                "LC_ALL": os.getenv("LC_ALL", "zh_CN.UTF-8")
            }
        else:
            return {}

    def get_data_source_config(self, source_name: str = "akshare") -> Dict[str, Any]:
        """获取数据源配置 - 包含编码和兼容性设置"""
        cache_key = f"data_source_config_{source_name}"
        if cache_key in self._cache:
            return self._cache[cache_key]
        
        # 优先使用YAML配置（已包含环境变量替换）
        adapter_config = self._load_yaml_config("adapter")
        if adapter_config and "data_sources" in adapter_config and source_name in adapter_config["data_sources"]:
            config = adapter_config["data_sources"][source_name]
            self._cache[cache_key] = config
            logger.info(f"获取{source_name}数据源配置成功(YAML+环境变量)")
            return config
        
        # 回退到纯环境变量配置
        config = self._get_data_source_env_fallback_config(source_name)
        self._cache[cache_key] = config
        logger.info(f"获取{source_name}数据源配置成功(环境变量回退)")
        return config

    def get_environment_config(self) -> Dict[str, Any]:
        """获取环境配置 - 用于解决编码问题"""
        return self.get_data_source_config("environment")

    # ================ 统一API ================

    def get_all_configs(self) -> Dict[str, Dict[str, Any]]:
        """获取所有配置"""
        return {
            "storage": {
                "redis": self.get_redis_config(),
                "mysql": self.get_mysql_config(), 
                "clickhouse": self.get_clickhouse_config(),
                "minio": self.get_minio_config()
            },
            "service": {
                "market_data": self.get_service_config("market_data"),
                "risk_management": self.get_service_config("risk_management"),
                "strategy": self.get_service_config("strategy"),
                "monitoring": self.get_service_config("monitoring")
            },
            "gateway": {
                "api_gateway": self.get_gateway_config("api_gateway"),
                "auth": self.get_gateway_config("auth")
            }
        }

    def clear_cache(self):
        """清除配置缓存"""
        self._cache.clear()
        logger.info("配置缓存已清除")

# 全局统一适配器实例
_unified_adapter = UnifiedConfigAdapter()

# ================ 同步API (向后兼容) ================

def get_redis_config() -> Dict[str, Any]:
    """获取Redis配置（同步版本）"""
    return _unified_adapter.get_redis_config()

def get_mysql_config() -> Dict[str, Any]:
    """获取MySQL配置（同步版本）"""
    return _unified_adapter.get_mysql_config()

def get_clickhouse_config() -> Dict[str, Any]:
    """获取ClickHouse配置（同步版本）"""
    return _unified_adapter.get_clickhouse_config()

def get_minio_config() -> Dict[str, Any]:
    """获取MinIO配置（同步版本）"""
    return _unified_adapter.get_minio_config()

def get_service_config(service_name: str = "market_data") -> Dict[str, Any]:
    """获取Service配置（同步版本）"""
    try:
        return asyncio.run(_unified_adapter.get_service_config(service_name))
    except Exception as e:
        logger.error(f"获取{service_name}服务配置失败: {e}")
        return _unified_adapter._get_service_env_fallback_config(service_name)

def get_gateway_config(gateway_type: str = "api_gateway") -> Dict[str, Any]:
    """获取Gateway配置（同步版本）"""
    try:
        return asyncio.run(_unified_adapter.get_gateway_config(gateway_type))
    except Exception as e:
        logger.error(f"获取{gateway_type}网关配置失败: {e}")
        return _unified_adapter._get_gateway_env_fallback_config(gateway_type)

def get_data_source_config(source_name: str = "akshare") -> Dict[str, Any]:
    """获取数据源配置（同步版本）"""
    try:
        return _unified_adapter.get_data_source_config(source_name)
    except Exception as e:
        logger.error(f"获取{source_name}数据源配置失败: {e}")
        return _unified_adapter._get_data_source_env_fallback_config(source_name)

def get_environment_config() -> Dict[str, Any]:
    """获取环境配置（同步版本）"""
    try:
        return _unified_adapter.get_environment_config()
    except Exception as e:
        logger.error(f"获取环境配置失败: {e}")
        return _unified_adapter._get_data_source_env_fallback_config("environment")

# ================ 异步API ================

def get_unified_config() -> Dict[str, Dict[str, Any]]:
    """获取统一配置（异步版本）"""
    return _unified_adapter.get_all_configs()

def get_config_async(config_type: str, config_name: str) -> Dict[str, Any]:
    """异步获取指定配置"""
    if config_type == "storage":
        if config_name == "redis":
            return _unified_adapter.get_redis_config()
        elif config_name == "mysql":
            return _unified_adapter.get_mysql_config()
        elif config_name == "clickhouse":
            return _unified_adapter.get_clickhouse_config()
        elif config_name == "minio":
            return _unified_adapter.get_minio_config()
    elif config_type == "service":
        return _unified_adapter.get_service_config(config_name)
    elif config_type == "gateway":
        return _unified_adapter.get_gateway_config(config_name)
    
    raise ValueError(f"不支持的配置类型: {config_type}.{config_name}")

# ================ 配置验证函数 ================

def validate_all_configs() -> Dict[str, Dict[str, bool]]:
    """验证所有配置的有效性"""
    results = {
        "storage": {},
        "service": {},
        "gateway": {}
    }
    
    # 验证存储配置
    for storage_type in ["redis", "mysql", "clickhouse", "minio"]:
        try:
            config = globals()[f"get_{storage_type}_config"]()
            results["storage"][storage_type] = bool(config.get("host") and config.get("port"))
        except Exception as e:
            logger.error(f"{storage_type}配置验证失败: {e}")
            results["storage"][storage_type] = False
    
    # 验证服务配置
    for service_type in ["market_data", "risk_management", "strategy", "monitoring"]:
        try:
            config = get_service_config(service_type)
            results["service"][service_type] = bool(config and len(config) > 0)
        except Exception as e:
            logger.error(f"{service_type}服务配置验证失败: {e}")
            results["service"][service_type] = False
    
    # 验证网关配置
    for gateway_type in ["api_gateway", "auth"]:
        try:
            config = get_gateway_config(gateway_type)
            results["gateway"][gateway_type] = bool(config and len(config) > 0)
        except Exception as e:
            logger.error(f"{gateway_type}网关配置验证失败: {e}")
            results["gateway"][gateway_type] = False

    return results

# ================ 兼容包装类（供老代码使用） ================

try:
    from types import SimpleNamespace
except Exception:  # 极端环境兼容
    class SimpleNamespace:  # type: ignore
        def __init__(self, **kwargs):
            for k, v in kwargs.items():
                setattr(self, k, v)


class ConfigurationManager:
    """
    兼容旧接口的配置管理器包装类。
    - 返回对象支持属性访问，例如 config.host 而非 config['host']。
    - 内部委托给 UnifiedConfigAdapter 实现。
    """

    def __init__(self) -> None:
        self._adapter = _unified_adapter

    def get_redis_config(self) -> SimpleNamespace:
        return SimpleNamespace(**self._adapter.get_redis_config())

    def get_mysql_config(self) -> SimpleNamespace:
        return SimpleNamespace(**self._adapter.get_mysql_config())

    def get_clickhouse_config(self) -> SimpleNamespace:
        return SimpleNamespace(**self._adapter.get_clickhouse_config())

    def get_minio_config(self) -> SimpleNamespace:
        return SimpleNamespace(**self._adapter.get_minio_config())

    def get_service_config(self, service_name: str = "market_data") -> SimpleNamespace:
        cfg = get_service_config(service_name)
        return SimpleNamespace(**cfg)

    def get_gateway_config(self, gateway_type: str = "api_gateway") -> SimpleNamespace:
        cfg = get_gateway_config(gateway_type)
        return SimpleNamespace(**cfg)
    

# ================ 工具函数 ================
# 注意：连接URL构建逻辑已移动到各自的连接管理器中
# - RedisConnectionManager.build_connection_url()
# - MySQLConnectionManager.build_connection_url()  
# - ClickHouseConnectionManager.build_connection_url()
# - MinIOConnectionManager.build_connection_url()

def print_config_summary():
    """打印配置摘要"""
    print("📊 五层架构配置摘要")
    print("="*60)
    
    validation_results = validate_all_configs()
    
    print("\n🏪 存储层 (L_STORAGE):")
    for storage_type, is_valid in validation_results["storage"].items():
        status = "✅ 有效" if is_valid else "❌ 无效"
        print(f"  {storage_type.upper():>12}: {status}")
    
    print("\n⚙️ 服务层 (L_SERVICE):")
    for service_type, is_valid in validation_results["service"].items():
        status = "✅ 有效" if is_valid else "❌ 无效"
        print(f"  {service_type.upper():>12}: {status}")
    
    print("\n🌐 网关层 (L_GATEWAY):")
    for gateway_type, is_valid in validation_results["gateway"].items():
        status = "✅ 有效" if is_valid else "❌ 无效"
        print(f"  {gateway_type.upper():>12}: {status}")
    
    print("="*60)
    print(f"统一配置可用: {'✅ 是' if UNIFIED_CONFIG_AVAILABLE else '❌ 否'}")

if __name__ == "__main__":
    # 测试统一配置适配器
    print("🧪 测试五层架构统一配置适配器")
    print_config_summary()
    
    print("\n📋 配置详情:")
    
    # 显示存储层配置
    print("\n🏪 存储层配置:")
    for storage_type in ["redis", "mysql", "clickhouse", "minio"]:
        try:
            config = globals()[f"get_{storage_type}_config"]()
            print(f"\n{storage_type.upper()}配置:")
            for key, value in config.items():
                if any(keyword in key.lower() for keyword in ['password', 'secret', 'token']):
                    print(f"  {key}: {'*' * len(str(value))}")
                else:
                    print(f"  {key}: {value}")
        except Exception as e:
            print(f"{storage_type.upper()}配置获取失败: {e}")
    
    # 显示服务层配置
    print("\n⚙️ 服务层配置:")
    for service_type in ["market_data", "risk_management"]:
        try:
            config = get_service_config(service_type)
            print(f"\n{service_type.upper()}配置:")
            for key, value in config.items():
                if any(keyword in key.lower() for keyword in ['password', 'secret', 'token']):
                    print(f"  {key}: {'*' * len(str(value))}")
                else:
                    print(f"  {key}: {value}")
        except Exception as e:
            print(f"{service_type.upper()}配置获取失败: {e}")
