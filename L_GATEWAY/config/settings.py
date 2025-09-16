#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: settings.py
Author: Claude-08 (Gateway Layer Developer)
Created: 2025-08-28
Modified: 2025-09-04 - 实施智能二层配置架构
Version: 2.0.0

Description:
    网关配置管理系统，支持环境变量和动态配置。
    
    核心功能:
    - 环境配置管理
    - 数据库连接配置
    - 交易配置管理
    - 安全配置
    
    配置架构更新: 实施智能二层配置架构
    - Layer1: 统一数据源层 (config.configuration_manager)
    - Layer2: 专业配置模型层 (本文件配置类)
"""

from typing import Optional, Dict, Any, List
from pydantic import BaseSettings, Field
import os

# 导入统一配置管理器 - Layer1数据源
try:
    from config.configuration_manager import (
        get_mysql_config, get_redis_config, get_clickhouse_config,
        get_minio_config
    )
    UNIFIED_CONFIG_AVAILABLE = True
except ImportError:
    UNIFIED_CONFIG_AVAILABLE = False


class DatabaseConfig(BaseSettings):
    """数据库配置 - 智能二层配置架构Layer2专业配置模型"""
    host: str
    port: int
    username: str
    password: str
    database: str
    pool_size: int
    max_overflow: int
    
    @classmethod
    def from_unified_config(cls) -> "DatabaseConfig":
        """从统一配置源创建数据库配置实例 - 智能二层架构Layer1+Layer2融合"""
        if not UNIFIED_CONFIG_AVAILABLE:
            # 环境变量回退配置
            return cls(
                host=os.getenv("DB_HOST", "localhost"),
                port=int(os.getenv("DB_PORT", "3306")),
                username=os.getenv("DB_USERNAME", "root"), 
                password=os.getenv("DB_PASSWORD", "860721"),
                database=os.getenv("DB_DATABASE", "lianghua_mysql"),
                pool_size=int(os.getenv("DB_POOL_SIZE", "10")),
                max_overflow=int(os.getenv("DB_MAX_OVERFLOW", "20"))
            )
        
        # Layer1: 从统一数据源获取MySQL配置 (消除重复配置)
        mysql_config = get_mysql_config()
        
        # Layer2: 适配到专业配置模型
        return cls(
            host=mysql_config["host"],
            port=mysql_config["port"],
            username=mysql_config["user"],  # 字段映射: user -> username
            password=mysql_config["password"],
            database=mysql_config["database"],
            pool_size=mysql_config.get("pool_size", 10),
            max_overflow=mysql_config.get("max_overflow", 20)
        )
    
    class Config:
        env_prefix = "DB_"


class RedisConfig(BaseSettings):
    """Redis配置 - 智能二层配置架构Layer2专业配置模型"""
    host: str
    port: int
    db: int
    password: Optional[str]
    pool_size: int
    
    @classmethod
    def from_unified_config(cls) -> "RedisConfig":
        """从统一配置源创建Redis配置实例 - 智能二层架构Layer1+Layer2融合"""
        if not UNIFIED_CONFIG_AVAILABLE:
            # 环境变量回退配置
            return cls(
                host=os.getenv("REDIS_HOST", "localhost"),
                port=int(os.getenv("REDIS_PORT", "6379")),
                db=int(os.getenv("REDIS_DB", "0")),
                password=os.getenv("REDIS_PASSWORD"),
                pool_size=int(os.getenv("REDIS_POOL_SIZE", "10"))
            )
        
        # Layer1: 从统一数据源获取Redis配置
        redis_config = get_redis_config()
        
        # Layer2: 适配到专业配置模型
        return cls(
            host=redis_config["host"],
            port=redis_config["port"],
            db=redis_config.get("db", 0),
            password=redis_config.get("password"),
            pool_size=redis_config.get("pool_size", 10)
        )
    
    class Config:
        env_prefix = "REDIS_"


class ClickHouseConfig(BaseSettings):
    """ClickHouse配置 - 智能二层配置架构Layer2专业配置模型"""
    host: str
    port: int  # TCP端口用于Python客户端
    http_port: int  # HTTP端口用于Web界面
    username: str
    password: str
    database: str
    
    @classmethod
    def from_unified_config(cls) -> "ClickHouseConfig":
        """从统一配置源创建ClickHouse配置实例 - 智能二层架构Layer1+Layer2融合"""
        if not UNIFIED_CONFIG_AVAILABLE:
            # 环境变量回退配置
            return cls(
                host=os.getenv("CLICKHOUSE_HOST", "localhost"),
                port=int(os.getenv("CLICKHOUSE_PORT", "9000")),
                http_port=int(os.getenv("CLICKHOUSE_HTTP_PORT", "8123")),
                username=os.getenv("CLICKHOUSE_USERNAME", "default"),
                password=os.getenv("CLICKHOUSE_PASSWORD", "860721"),
                database=os.getenv("CLICKHOUSE_DATABASE", "lianghua_clickhouse")
            )
        
        # Layer1: 从统一数据源获取ClickHouse配置
        clickhouse_config = get_clickhouse_config()
        
        # Layer2: 适配到专业配置模型
        return cls(
            host=clickhouse_config["host"],
            port=clickhouse_config.get("tcp_port", clickhouse_config["port"]),
            http_port=clickhouse_config.get("port", 8123),  # HTTP端口
            username=clickhouse_config["user"],  # 字段映射: user -> username
            password=clickhouse_config["password"],
            database=clickhouse_config["database"]
        )
    
    class Config:
        env_prefix = "CLICKHOUSE_"


class TradingConfig(BaseSettings):
    """交易配置"""
    qmt_host: str = Field(default="localhost", env="QMT_HOST")
    qmt_port: int = Field(default=8080, env="QMT_PORT")
    account_id: str = Field(default="8886163456", env="QMT_ACCOUNT_ID")
    max_position_ratio: float = Field(default=0.1, env="MAX_POSITION_RATIO")
    risk_limit_daily: float = Field(default=0.02, env="RISK_LIMIT_DAILY")
    
    class Config:
        env_prefix = "TRADING_"


class SecurityConfig(BaseSettings):
    """安全配置"""
    jwt_secret_key: str = Field(default="lianghua_secret_key_2025", env="JWT_SECRET_KEY")
    jwt_algorithm: str = Field(default="HS256", env="JWT_ALGORITHM")
    access_token_expire_minutes: int = Field(default=30, env="ACCESS_TOKEN_EXPIRE_MINUTES")
    refresh_token_expire_days: int = Field(default=7, env="REFRESH_TOKEN_EXPIRE_DAYS")
    
    class Config:
        env_prefix = "SECURITY_"


class GatewayConfig(BaseSettings):
    """网关配置"""
    host: str = Field(default="0.0.0.0", env="GATEWAY_HOST")
    port: int = Field(default=8000, env="GATEWAY_PORT")
    workers: int = Field(default=1, env="GATEWAY_WORKERS")
    debug: bool = Field(default=True, env="GATEWAY_DEBUG")
    
    # CORS配置
    allowed_origins: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:8080"],
        env="GATEWAY_ALLOWED_ORIGINS"
    )
    
    # 限流配置
    rate_limit_per_minute: int = Field(default=100, env="RATE_LIMIT_PER_MINUTE")
    
    # 熔断器配置
    circuit_breaker_failure_threshold: int = Field(default=5, env="CB_FAILURE_THRESHOLD")
    circuit_breaker_timeout_seconds: int = Field(default=60, env="CB_TIMEOUT_SECONDS")
    
    class Config:
        env_prefix = "GATEWAY_"


class GatewaySettings:
    """网关统一配置管理器"""
    
    def __init__(self):
        self._database_config = None
        self._redis_config = None
        self._clickhouse_config = None
        self._trading_config = None
        self._security_config = None
        self._gateway_config = None
    
    @property
    def database_config(self) -> DatabaseConfig:
        if self._database_config is None:
            self._database_config = DatabaseConfig()
        return self._database_config
    
    @property
    def redis_config(self) -> RedisConfig:
        if self._redis_config is None:
            self._redis_config = RedisConfig()
        return self._redis_config
    
    @property
    def clickhouse_config(self) -> ClickHouseConfig:
        if self._clickhouse_config is None:
            self._clickhouse_config = ClickHouseConfig()
        return self._clickhouse_config
    
    @property
    def trading_config(self) -> TradingConfig:
        if self._trading_config is None:
            self._trading_config = TradingConfig()
        return self._trading_config
    
    @property
    def security_config(self) -> SecurityConfig:
        if self._security_config is None:
            self._security_config = SecurityConfig()
        return self._security_config
    
    @property
    def gateway_config(self) -> GatewayConfig:
        if self._gateway_config is None:
            self._gateway_config = GatewayConfig()
        return self._gateway_config
    
    def get_all_configs(self) -> Dict[str, Any]:
        """获取所有配置"""
        return {
            "database": self.database_config.dict(),
            "redis": self.redis_config.dict(),
            "clickhouse": self.clickhouse_config.dict(),
            "trading": self.trading_config.dict(),
            "security": self.security_config.dict(),
            "gateway": self.gateway_config.dict()
        }


# 全局配置实例
_gateway_settings = None


def get_gateway_settings() -> GatewaySettings:
    """获取全局网关配置"""
    global _gateway_settings
    if _gateway_settings is None:
        _gateway_settings = GatewaySettings()
    return _gateway_settings


# 导入集成配置
from L_GATEWAY.api_gateway.src.config.integration import (
    GatewayIntegrationConfig,
    get_integration_config,
    get_service_endpoint,
    call_service_layer
)