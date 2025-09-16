#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: connection_managers.py
Author: lianghuakaifa_v2 配置边界清理
Created: 2025-09-03
Version: v1.0

Description:
    连接管理器集合 - 从配置系统中迁移出的连接URL构建逻辑
    
    职责边界:
    - 配置系统(configuration_manager.py): 只提供配置数据
    - 连接管理器(本文件): 负责连接字符串构建和连接管理
    
    架构改进:
    - 清晰的职责分离
    - 符合单一职责原则
    - 便于测试和维护
"""

from typing import Dict, Any, Optional
from urllib.parse import quote_plus
import logging

logger = logging.getLogger(__name__)


class BaseConnectionManager:
    """连接管理器基类"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.validate_config()
    
    def validate_config(self) -> None:
        """验证配置完整性 - 子类可重写"""
        required_fields = self.get_required_fields()
        missing_fields = [field for field in required_fields if field not in self.config]
        if missing_fields:
            raise ValueError(f"配置缺失必需字段: {missing_fields}")
    
    def get_required_fields(self) -> list:
        """获取必需配置字段 - 子类必须实现"""
        raise NotImplementedError("子类必须实现get_required_fields方法")
    
    def build_connection_url(self) -> str:
        """构建连接URL - 子类必须实现"""
        raise NotImplementedError("子类必须实现build_connection_url方法")


class RedisConnectionManager(BaseConnectionManager):
    """Redis连接管理器"""
    
    def get_required_fields(self) -> list:
        return ["host", "port", "db"]
    
    def build_connection_url(self) -> str:
        """构建Redis连接URL
        
        格式: redis://[password@]host:port/db
        示例: redis://:mypassword@localhost:6379/0
        """
        host = self.config["host"]
        port = self.config["port"]
        db = self.config.get("db", 0)
        password = self.config.get("password")
        
        # 构建密码部分
        auth_part = ""
        if password:
            # URL编码密码，处理特殊字符
            encoded_password = quote_plus(str(password))
            auth_part = f":{encoded_password}@"
        
        connection_url = f"redis://{auth_part}{host}:{port}/{db}"
        logger.debug(f"构建Redis连接URL: redis://***@{host}:{port}/{db}")
        return connection_url
    
    def build_async_connection_url(self) -> str:
        """构建异步Redis连接URL (aioredis)"""
        return self.build_connection_url().replace("redis://", "redis://")


class MySQLConnectionManager(BaseConnectionManager):
    """MySQL连接管理器"""
    
    def get_required_fields(self) -> list:
        return ["host", "port", "user", "password", "database"]
    
    def build_connection_url(self) -> str:
        """构建MySQL连接URL
        
        格式: mysql://user:password@host:port/database
        示例: mysql://root:mypassword@localhost:3306/mydb
        """
        host = self.config["host"]
        port = self.config["port"]
        user = self.config["user"]
        password = self.config["password"]
        database = self.config["database"]
        
        # URL编码用户名和密码
        encoded_user = quote_plus(str(user))
        encoded_password = quote_plus(str(password))
        
        connection_url = f"mysql://{encoded_user}:{encoded_password}@{host}:{port}/{database}"
        logger.debug(f"构建MySQL连接URL: mysql://{user}:***@{host}:{port}/{database}")
        return connection_url
    
    def build_async_connection_url(self) -> str:
        """构建异步MySQL连接URL (aiomysql)"""
        # aiomysql使用相同的URL格式
        return self.build_connection_url()
    
    def build_sqlalchemy_url(self, async_mode: bool = False) -> str:
        """构建SQLAlchemy连接URL"""
        base_url = self.build_connection_url()
        if async_mode:
            # 异步SQLAlchemy URL
            return base_url.replace("mysql://", "mysql+aiomysql://")
        else:
            # 同步SQLAlchemy URL
            return base_url.replace("mysql://", "mysql+pymysql://")


class ClickHouseConnectionManager(BaseConnectionManager):
    """ClickHouse连接管理器"""
    
    def get_required_fields(self) -> list:
        return ["host", "port", "user", "database"]
    
    def build_connection_url(self) -> str:
        """构建ClickHouse HTTP连接URL
        
        格式: http://user:password@host:port/database
        示例: http://default:mypassword@127.0.0.1:8123/mydb
        """
        host = self.config["host"]
        port = self.config["port"]
        user = self.config["user"]
        password = self.config.get("password", "")
        database = self.config["database"]
        
        # URL编码认证信息
        encoded_user = quote_plus(str(user))
        encoded_password = quote_plus(str(password)) if password else ""
        
        # 构建认证部分
        auth_part = f"{encoded_user}:{encoded_password}@" if encoded_user else ""
        
        connection_url = f"http://{auth_part}{host}:{port}/{database}"
        logger.debug(f"构建ClickHouse HTTP连接URL: http://{user}:***@{host}:{port}/{database}")
        return connection_url
    
    def build_tcp_connection_url(self) -> str:
        """构建ClickHouse TCP连接URL (clickhouse-driver)
        
        格式: clickhouse://user:password@host:tcp_port/database
        """
        host = self.config["host"]
        tcp_port = self.config.get("tcp_port", 9000)  # 默认TCP端口
        user = self.config["user"]
        password = self.config.get("password", "")
        database = self.config["database"]
        
        encoded_user = quote_plus(str(user))
        encoded_password = quote_plus(str(password)) if password else ""
        
        auth_part = f"{encoded_user}:{encoded_password}@" if encoded_user else ""
        
        connection_url = f"clickhouse://{auth_part}{host}:{tcp_port}/{database}"
        logger.debug(f"构建ClickHouse TCP连接URL: clickhouse://{user}:***@{host}:{tcp_port}/{database}")
        return connection_url


class MinIOConnectionManager(BaseConnectionManager):
    """MinIO连接管理器"""
    
    def get_required_fields(self) -> list:
        return ["host", "port", "access_key", "secret_key"]
    
    def build_connection_url(self) -> str:
        """构建MinIO连接URL
        
        格式: http(s)://access_key:secret_key@host:port
        示例: http://minioadmin:minioadmin@localhost:9001
        """
        host = self.config["host"]
        port = self.config["port"]
        access_key = self.config["access_key"]
        secret_key = self.config["secret_key"]
        secure = self.config.get("secure", False)
        
        # 协议选择
        protocol = "https" if secure else "http"
        
        # URL编码认证信息
        encoded_access_key = quote_plus(str(access_key))
        encoded_secret_key = quote_plus(str(secret_key))
        
        connection_url = f"{protocol}://{encoded_access_key}:{encoded_secret_key}@{host}:{port}"
        logger.debug(f"构建MinIO连接URL: {protocol}://***:***@{host}:{port}")
        return connection_url
    
    def get_endpoint_url(self) -> str:
        """获取MinIO端点URL (不包含认证信息)"""
        host = self.config["host"]
        port = self.config["port"]
        secure = self.config.get("secure", False)
        protocol = "https" if secure else "http"
        
        return f"{protocol}://{host}:{port}"


# ================ 工厂函数 ================

def create_connection_manager(storage_type: str, config: Dict[str, Any]) -> BaseConnectionManager:
    """连接管理器工厂函数"""
    managers = {
        "redis": RedisConnectionManager,
        "mysql": MySQLConnectionManager,
        "clickhouse": ClickHouseConnectionManager,
        "minio": MinIOConnectionManager
    }
    
    if storage_type not in managers:
        raise ValueError(f"不支持的存储类型: {storage_type}")
    
    return managers[storage_type](config)


def get_connection_url(storage_type: str, config: Dict[str, Any]) -> str:
    """便捷函数：获取存储连接URL"""
    manager = create_connection_manager(storage_type, config)
    return manager.build_connection_url()


# ================ 使用示例 ================

if __name__ == "__main__":
    # 使用示例
    from config.configuration_manager import get_redis_config, get_mysql_config
    
    # Redis连接管理器示例
    redis_config = get_redis_config()
    redis_manager = RedisConnectionManager(redis_config)
    redis_url = redis_manager.build_connection_url()
    print(f"Redis连接URL: {redis_url}")
    
    # MySQL连接管理器示例
    mysql_config = get_mysql_config()
    mysql_manager = MySQLConnectionManager(mysql_config)
    mysql_url = mysql_manager.build_connection_url()
    sqlalchemy_url = mysql_manager.build_sqlalchemy_url(async_mode=True)
    print(f"MySQL连接URL: {mysql_url}")
    print(f"SQLAlchemy异步URL: {sqlalchemy_url}")
    
    # 工厂函数示例
    clickhouse_config = {"host": "127.0.0.1", "port": 8123, "user": "default", "database": "test"}
    ch_manager = create_connection_manager("clickhouse", clickhouse_config)
    ch_url = ch_manager.build_connection_url()
    print(f"ClickHouse连接URL: {ch_url}")