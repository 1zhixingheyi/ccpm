#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: data_download_config.py
Author: 量化交易系统 - 配置管理专家
Created: 2025-09-01
Version: 1.0.0

Description:
    数据下载服务配置管理
    基于Pydantic v2的企业级配置系统，支持环境变量覆盖
    集成四层存储架构配置和数据质量验证标准
"""

import os
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from datetime import datetime


class DatabaseConfig(BaseModel):
    """数据库配置"""
    mysql_host: str = Field(default="localhost", description="MySQL主机")
    mysql_port: int = Field(default=3306, description="MySQL端口")
    mysql_user: str = Field(default="root", description="MySQL用户名")
    mysql_password: str = Field(default="860721", description="MySQL密码")
    mysql_database: str = Field(default="lianghua_mysql", description="MySQL数据库名")
    
    # 四层存储配置
    redis_host: str = Field(default="localhost", description="Redis主机")
    redis_port: int = Field(default=6379, description="Redis端口")
    redis_db: int = Field(default=0, description="Redis数据库")
    redis_password: Optional[str] = Field(default=None, description="Redis密码")
    
    clickhouse_host: str = Field(default="127.0.0.1", description="ClickHouse主机")
    clickhouse_port: int = Field(default=9000, description="ClickHouse TCP端口")
    clickhouse_http_port: int = Field(default=8123, description="ClickHouse HTTP端口")
    clickhouse_user: str = Field(default="default", description="ClickHouse用户名")
    clickhouse_password: str = Field(default="860721", description="ClickHouse密码")
    clickhouse_database: str = Field(default="default", description="ClickHouse数据库")
    
    minio_host: str = Field(default="localhost", description="MinIO主机")
    minio_port: int = Field(default=9001, description="MinIO端口")
    minio_access_key: str = Field(default="lianghua_minio", description="MinIO访问密钥")
    minio_secret_key: str = Field(default="liuyan860721", description="MinIO秘密密钥")
    minio_bucket: str = Field(default="lianghua-minio", description="MinIO存储桶")
    
    def get_database_url(self, db_type: str = 'mysql') -> str:
        """获取数据库连接URL"""
        if db_type == 'mysql':
            return f"mysql+aiomysql://{self.mysql_user}:{self.mysql_password}@{self.mysql_host}:{self.mysql_port}/{self.mysql_database}"
        elif db_type == 'redis':
            auth_str = f":{self.redis_password}@" if self.redis_password else ""
            return f"redis://{auth_str}{self.redis_host}:{self.redis_port}/{self.redis_db}"
        elif db_type == 'clickhouse':
            return f"clickhouse://{self.clickhouse_user}:{self.clickhouse_password}@{self.clickhouse_host}:{self.clickhouse_port}/{self.clickhouse_database}"
        else:
            raise ValueError(f"不支持的数据库类型: {db_type}")


class APIConfig(BaseModel):
    """API配置"""
    akshare_enabled: bool = Field(default=True, description="启用AKShare")
    tushare_enabled: bool = Field(default=True, description="启用Tushare")
    qmt_enabled: bool = Field(default=False, description="启用QMT")
    
    # API限流配置
    api_rate_limit_per_second: int = Field(default=10, description="每秒API请求限制")
    api_timeout: int = Field(default=30, description="API超时时间(秒)")
    api_retry_count: int = Field(default=3, description="API重试次数")
    api_retry_delay: float = Field(default=1.0, description="API重试延迟(秒)")


class DownloadStrategyConfig(BaseModel):
    """下载策略配置"""
    batch_size: int = Field(default=50, description="批次大小")
    concurrent_requests: int = Field(default=5, description="并发请求数")
    max_historical_days: int = Field(default=365, description="最大历史天数")
    
    # 股票池配置
    stock_pools: Dict[str, List[str]] = Field(
        default={
            "active": [
                "000001.SZ", "000002.SZ", "600000.SH", "600036.SH", "000858.SZ",
                "600519.SH", "002415.SZ", "300059.SZ", "600276.SH", "000166.SZ",
                "002304.SZ", "600309.SH", "000725.SZ", "300014.SZ", "002594.SZ"
            ],
            "large_cap": [
                "600519.SH", "000858.SZ", "600036.SH", "600000.SH", "000001.SZ",
                "600276.SH", "000002.SZ", "002415.SZ", "600887.SH", "601318.SH"
            ],
            "growth": [
                "300059.SZ", "002304.SZ", "300015.SZ", "002594.SZ", "000725.SZ",
                "300014.SZ", "002415.SZ", "300782.SZ", "002271.SZ", "300760.SZ"
            ],
            "financial": [
                "600000.SH", "600036.SH", "000001.SZ", "000002.SZ", "601318.SH",
                "600519.SH", "601398.SH", "600887.SH", "601166.SH", "000858.SZ"
            ],
            "tech": [
                "000858.SZ", "300059.SZ", "002415.SZ", "300015.SZ", "002304.SZ",
                "300014.SZ", "002594.SZ", "300782.SZ", "002271.SZ", "300760.SZ"
            ],
            "test": [
                "000001.SZ", "600000.SH"
            ],
            "all": []  # 将在初始化时填充所有股票
        },
        description="股票池配置"
    )
    
    # 保持向后兼容性
    @property
    def active_stocks(self) -> List[str]:
        return self.stock_pools["active"]


class DataQualityConfig(BaseModel):
    """数据质量配置"""
    enable_validation: bool = Field(default=True, description="启用数据验证")
    enable_deduplication: bool = Field(default=True, description="启用去重")
    enable_cleaning: bool = Field(default=True, description="启用数据清洗")
    
    # 必需字段配置
    required_lhb_fields: List[str] = Field(
        default=["symbol", "trade_date", "rank", "lhb_net_amount"],
        description="龙虎榜必需字段"
    )
    
    required_fund_flow_fields: List[str] = Field(
        default=["symbol", "date", "close", "pct_chg"],
        description="资金流向必需字段"
    )
    
    # 数据范围验证
    max_price_range: float = Field(default=1000.0, description="最大价格范围")
    max_pct_change: float = Field(default=20.0, description="最大涨跌幅(%)")


class MonitoringConfig(BaseModel):
    """监控配置"""
    log_level: str = Field(default="INFO", description="日志级别")
    enable_performance_metrics: bool = Field(default=True, description="启用性能指标")
    enable_alerts: bool = Field(default=False, description="启用告警")
    
    # 性能阈值
    response_time_threshold: float = Field(default=5.0, description="响应时间阈值(秒)")
    error_rate_threshold: float = Field(default=0.1, description="错误率阈值")


class FourLayerStorageConfig(BaseModel):
    """四层存储架构配置"""
    enabled: bool = Field(default=True, description="启用四层存储架构")
    
    # 存储层配置
    hot_layer_ttl: int = Field(default=3600, description="HOT层TTL(秒)")
    warm_layer_ttl: int = Field(default=86400, description="WARM层TTL(秒)")
    cool_layer_ttl: int = Field(default=604800, description="COOL层TTL(秒)")
    
    # 路由规则
    hot_layer_days: int = Field(default=0, description="HOT层天数(今日)")
    warm_layer_days: int = Field(default=7, description="WARM层天数(一周内)")
    cool_layer_days: int = Field(default=90, description="COOL层天数(三个月内)")
    
    # 性能配置
    cache_hit_target: float = Field(default=0.8, description="缓存命中率目标")
    connection_pool_size: int = Field(default=10, description="连接池大小")


class DataDownloadConfig(BaseModel):
    """数据下载总配置"""
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    api: APIConfig = Field(default_factory=APIConfig)
    download_strategy: DownloadStrategyConfig = Field(default_factory=DownloadStrategyConfig)
    data_quality: DataQualityConfig = Field(default_factory=DataQualityConfig)
    monitoring: MonitoringConfig = Field(default_factory=MonitoringConfig)
    four_layer_storage: FourLayerStorageConfig = Field(default_factory=FourLayerStorageConfig)
    
    @classmethod
    def load_from_env(cls) -> 'DataDownloadConfig':
        """从环境变量加载配置"""
        config = cls()
        
        # 数据库配置环境变量覆盖
        config.database.mysql_host = os.getenv("MYSQL_HOST", config.database.mysql_host)
        config.database.mysql_port = int(os.getenv("MYSQL_PORT", config.database.mysql_port))
        config.database.mysql_user = os.getenv("MYSQL_USER", config.database.mysql_user)
        config.database.mysql_password = os.getenv("MYSQL_PASSWORD", config.database.mysql_password)
        config.database.mysql_database = os.getenv("MYSQL_DATABASE", config.database.mysql_database)
        
        config.database.redis_host = os.getenv("REDIS_HOST", config.database.redis_host)
        config.database.redis_port = int(os.getenv("REDIS_PORT", config.database.redis_port))
        config.database.redis_db = int(os.getenv("REDIS_DB", config.database.redis_db))
        
        config.database.clickhouse_host = os.getenv("CLICKHOUSE_HOST", config.database.clickhouse_host)
        config.database.clickhouse_port = int(os.getenv("CLICKHOUSE_PORT", config.database.clickhouse_port))
        config.database.clickhouse_user = os.getenv("CLICKHOUSE_USER", config.database.clickhouse_user)
        config.database.clickhouse_password = os.getenv("CLICKHOUSE_PASSWORD", config.database.clickhouse_password)
        
        config.database.minio_host = os.getenv("MINIO_HOST", config.database.minio_host)
        config.database.minio_port = int(os.getenv("MINIO_PORT", config.database.minio_port))
        config.database.minio_access_key = os.getenv("MINIO_ACCESS_KEY", config.database.minio_access_key)
        config.database.minio_secret_key = os.getenv("MINIO_SECRET_KEY", config.database.minio_secret_key)
        
        # 监控配置
        config.monitoring.log_level = os.getenv("LOG_LEVEL", config.monitoring.log_level)
        
        # 四层存储配置
        config.four_layer_storage.enabled = os.getenv("FOUR_LAYER_STORAGE_ENABLED", "true").lower() == "true"
        
        return config


# 全局配置实例
_config_instance: Optional[DataDownloadConfig] = None
_strategy_config_instance: Optional[DownloadStrategyConfig] = None


def get_config() -> DataDownloadConfig:
    """获取全局配置实例"""
    global _config_instance
    if _config_instance is None:
        _config_instance = DataDownloadConfig.load_from_env()
    return _config_instance


def get_download_strategy_config() -> DownloadStrategyConfig:
    """获取下载策略配置实例"""
    global _strategy_config_instance
    if _strategy_config_instance is None:
        _strategy_config_instance = get_config().download_strategy
    return _strategy_config_instance


def get_database_config() -> DatabaseConfig:
    """获取数据库配置实例"""
    return get_config().database


def get_four_layer_storage_config() -> FourLayerStorageConfig:
    """获取四层存储配置实例"""
    return get_config().four_layer_storage


# 导出主要配置类和函数
__all__ = [
    'DataDownloadConfig',
    'DatabaseConfig', 
    'APIConfig',
    'DownloadStrategyConfig',
    'DataQualityConfig',
    'MonitoringConfig',
    'FourLayerStorageConfig',
    'get_config',
    'get_download_strategy_config',
    'get_database_config',
    'get_four_layer_storage_config'
]