#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: neo4j_config.py
Author: 量化交易系统 - Neo4j配置专家
Created: 2025-09-02
Version: 1.0.0

Description:
    Neo4j知识图谱数据库配置管理
    集成到统一配置管理系统中，支持环境变量覆盖
"""

import os
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field, validator
import logging

logger = logging.getLogger(__name__)

class Neo4jConfig(BaseModel):
    """Neo4j配置模型"""
    
    # 连接配置
    uri: str = Field(default="bolt://localhost:7687", description="Neo4j连接URI")
    user: str = Field(default="neo4j", description="Neo4j用户名")
    password: str = Field(default="liuyan860721", description="Neo4j密码")
    database: str = Field(default="lianghuakaifa", description="Neo4j数据库名")
    
    # 连接池配置
    max_connection_lifetime: int = Field(default=3600, description="连接最大生命周期(秒)")
    max_connection_pool_size: int = Field(default=100, description="连接池最大连接数")
    connection_acquisition_timeout: int = Field(default=60, description="连接获取超时(秒)")
    
    # 查询配置
    query_timeout: int = Field(default=300, description="查询超时时间(秒)")
    max_retry_time: int = Field(default=30, description="最大重试时间(秒)")
    
    # 数据更新配置
    batch_size: int = Field(default=1000, description="批量操作大小")
    enable_constraint_creation: bool = Field(default=True, description="启用约束创建")
    enable_index_creation: bool = Field(default=True, description="启用索引创建")
    
    # 日志配置
    log_queries: bool = Field(default=False, description="是否记录查询日志")
    log_query_parameters: bool = Field(default=False, description="是否记录查询参数")
    
    @validator('uri')
    def validate_uri(cls, v):
        """验证URI格式"""
        if not v.startswith(('bolt://', 'neo4j://', 'neo4j+s://', 'bolt+s://')):
            raise ValueError('Neo4j URI必须以bolt://、neo4j://、neo4j+s://或bolt+s://开头')
        return v
    
    @validator('password')
    def validate_password(cls, v):
        """验证密码强度"""
        if len(v) < 6:
            logger.warning("Neo4j密码长度小于6位，建议使用更强的密码")
        return v
    
    def get_driver_config(self) -> Dict[str, Any]:
        """获取Neo4j驱动配置"""
        return {
            'max_connection_lifetime': self.max_connection_lifetime,
            'max_connection_pool_size': self.max_connection_pool_size,
            'connection_acquisition_timeout': self.connection_acquisition_timeout,
        }
    
    def get_session_config(self) -> Dict[str, Any]:
        """获取会话配置"""
        config = {
            'default_access_mode': 'WRITE',
        }
        if self.database != 'neo4j':
            config['database'] = self.database
        return config

def get_neo4j_config() -> Neo4jConfig:
    """获取Neo4j配置(支持环境变量覆盖)"""
    config = Neo4jConfig(
        uri=os.getenv('NEO4J_URI', 'bolt://localhost:7687'),
        user=os.getenv('NEO4J_USER', 'neo4j'),
        password=os.getenv('NEO4J_PASSWORD', 'liuyan860721'),
        database=os.getenv('NEO4J_DATABASE', 'lianghuakaifa'),
        
        # 连接池配置
        max_connection_lifetime=int(os.getenv('NEO4J_MAX_CONNECTION_LIFETIME', '3600')),
        max_connection_pool_size=int(os.getenv('NEO4J_MAX_CONNECTION_POOL_SIZE', '100')),
        connection_acquisition_timeout=int(os.getenv('NEO4J_CONNECTION_TIMEOUT', '60')),
        
        # 查询配置
        query_timeout=int(os.getenv('NEO4J_QUERY_TIMEOUT', '300')),
        max_retry_time=int(os.getenv('NEO4J_MAX_RETRY_TIME', '30')),
        
        # 数据更新配置
        batch_size=int(os.getenv('NEO4J_BATCH_SIZE', '1000')),
        enable_constraint_creation=os.getenv('NEO4J_ENABLE_CONSTRAINTS', 'true').lower() == 'true',
        enable_index_creation=os.getenv('NEO4J_ENABLE_INDEXES', 'true').lower() == 'true',
        
        # 日志配置
        log_queries=os.getenv('NEO4J_LOG_QUERIES', 'false').lower() == 'true',
        log_query_parameters=os.getenv('NEO4J_LOG_PARAMS', 'false').lower() == 'true',
    )
    
    logger.info(f"Neo4j配置已加载: {config.uri}")
    return config

# 预设配置模板
DEVELOPMENT_CONFIG = Neo4jConfig(
    uri="bolt://localhost:7687",
    user="neo4j", 
    password="dev_password",
    log_queries=True,
    log_query_parameters=True
)

PRODUCTION_CONFIG = Neo4jConfig(
    uri="bolt://neo4j-prod:7687",
    user="neo4j_prod",
    password="strong_prod_password", 
    max_connection_pool_size=200,
    query_timeout=600,
    log_queries=False,
    log_query_parameters=False
)

TESTING_CONFIG = Neo4jConfig(
    uri="bolt://localhost:7687",
    user="neo4j",
    password="test_password",
    database="test",
    batch_size=100,
    log_queries=True
)