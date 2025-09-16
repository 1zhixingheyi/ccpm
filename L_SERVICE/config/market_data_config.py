#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
📊 市场数据服务专业配置模型

基于智能二层配置架构:
- Layer1: config.configuration_manager (统一数据源)
- Layer2: 专业配置模型 (业务验证和类型安全)

File Version: v1.0
Created Date: 2025-09-04
Author: Claude-Sonnet4 (L_SERVICE层配置实施)
Purpose: 市场数据服务的专业配置管理和验证
"""

from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field, validator
from enum import Enum

# 导入统一配置管理器
from config.configuration_manager import get_service_config, get_data_source_config


class DataSourceType(str, Enum):
    """数据源类型"""
    AKSHARE = "akshare"
    TUSHARE = "tushare"
    QMT = "qmt"
    INTERNAL = "internal"


class DataQualityLevel(str, Enum):
    """数据质量等级"""
    HIGH = "high"        # 高质量数据，严格验证
    MEDIUM = "medium"    # 中等质量数据，基本验证
    LOW = "low"          # 低质量数据，最小验证


class MarketDataServiceConfig(BaseModel):
    """市场数据服务专业配置模型"""
    
    # 基础配置
    service_name: str = Field(default="market_data_service", description="服务名称")
    enabled: bool = Field(default=True, description="服务是否启用")
    
    # 数据源配置
    primary_data_source: DataSourceType = Field(default=DataSourceType.AKSHARE, description="主要数据源")
    fallback_data_sources: List[DataSourceType] = Field(default_factory=list, description="备用数据源")
    
    # 性能配置
    max_concurrent_requests: int = Field(default=10, ge=1, le=100, description="最大并发请求数")
    request_timeout_seconds: int = Field(default=30, ge=5, le=300, description="请求超时时间")
    cache_ttl_seconds: int = Field(default=300, ge=0, description="缓存生存时间")
    
    # 数据质量配置
    data_quality_threshold: float = Field(default=0.95, ge=0.0, le=1.0, description="数据质量阈值")
    enable_data_validation: bool = Field(default=True, description="启用数据验证")
    quality_level: DataQualityLevel = Field(default=DataQualityLevel.HIGH, description="数据质量等级")
    
    # 重试配置
    max_retry_attempts: int = Field(default=3, ge=0, le=10, description="最大重试次数")
    retry_delay_seconds: float = Field(default=1.0, ge=0.1, le=60.0, description="重试延迟时间")
    
    # AKShare配置
    akshare_timeout: int = Field(default=30, ge=5, le=300, description="AKShare超时时间")
    akshare_encoding: str = Field(default="utf-8", description="AKShare编码")
    
    # Tushare配置
    tushare_token: Optional[str] = Field(default=None, description="Tushare API Token")
    tushare_max_calls_per_minute: int = Field(default=500, ge=1, description="Tushare最大调用频率")
    
    @classmethod
    def from_unified_config(cls) -> "MarketDataServiceConfig":
        """从统一配置源创建市场数据服务配置"""
        # Layer1: 获取统一配置数据
        service_config = get_service_config("market_data")
        akshare_config = get_data_source_config("akshare")
        tushare_config = get_data_source_config("tushare")
        
        # Layer2: 结合专业配置验证
        return cls(
            # 服务基础配置
            max_concurrent_requests=service_config.get("max_concurrent_requests", 10),
            data_quality_threshold=service_config.get("data_quality_threshold", 0.95),
            cache_ttl=service_config.get("cache_ttl", 300),
            
            # AKShare配置映射
            akshare_timeout=akshare_config.get("timeout", 30),
            akshare_encoding=akshare_config.get("encoding", "utf-8"),
            
            # Tushare配置映射
            tushare_token=tushare_config.get("token"),
            tushare_max_calls_per_minute=tushare_config.get("max_calls_per_minute", 500),
            
            # 默认配置
            primary_data_source=DataSourceType.AKSHARE,
            fallback_data_sources=[DataSourceType.TUSHARE],
            quality_level=DataQualityLevel.HIGH
        )
    
    @validator('fallback_data_sources')
    def validate_fallback_sources(cls, v, values):
        """验证备用数据源不能包含主数据源"""
        if 'primary_data_source' in values and values['primary_data_source'] in v:
            raise ValueError("备用数据源不能包含主数据源")
        return v
    
    @validator('max_concurrent_requests')
    def validate_concurrent_requests(cls, v, values):
        """验证并发请求数的合理性"""
        if v > 50:
            import warnings
            warnings.warn(f"并发请求数{v}可能过高，建议不超过50")
        return v
    
    def get_data_source_config(self, source_type: DataSourceType) -> Dict[str, Any]:
        """获取特定数据源的配置"""
        if source_type == DataSourceType.AKSHARE:
            return {
                "timeout": self.akshare_timeout,
                "encoding": self.akshare_encoding,
                "max_concurrent": self.max_concurrent_requests
            }
        elif source_type == DataSourceType.TUSHARE:
            return {
                "token": self.tushare_token,
                "max_calls_per_minute": self.tushare_max_calls_per_minute,
                "timeout": self.request_timeout_seconds
            }
        else:
            return {}
    
    def is_data_source_enabled(self, source_type: DataSourceType) -> bool:
        """检查数据源是否启用"""
        if source_type == self.primary_data_source:
            return True
        return source_type in self.fallback_data_sources
    
    class Config:
        extra = "allow"
        json_schema_extra = {
            "example": {
                "service_name": "market_data_service",
                "enabled": True,
                "primary_data_source": "akshare",
                "fallback_data_sources": ["tushare"],
                "max_concurrent_requests": 10,
                "data_quality_threshold": 0.95,
                "tushare_token": "your_tushare_token_here"
            }
        }