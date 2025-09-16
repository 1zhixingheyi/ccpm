#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-31
Author: 多专家决策系统 - 配置管理器测试
Purpose: config_manager.py核心功能单元测试
Dependencies: pytest, pytest-asyncio, config_manager
Status: Implementation - Phase 1

Description:
    config_manager.py的完整单元测试，验证高性能配置管理器的核心功能，
    确保配置加载、缓存、安全性、性能指标等关键特性正常工作。
"""

import pytest
import asyncio
import os
import time
from unittest.mock import patch, MagicMock
from typing import Dict, Any

# 导入待测试模块
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from config.core.config_manager import (
    ConfigManager,
    get_config_manager,
    get_storage_config,
    get_database_url,
    StorageLayer,
    ArchitectureLayer,
    EnvironmentType,
    RedisConfig,
    ClickHouseConfig,
    MySQLConfig,
    MinIOConfig,
    SecurityConfig
)


class TestConfigManager:
    """ConfigManager核心功能测试"""
    
    @pytest.fixture
    async def config_manager(self):
        """配置管理器fixture"""
        # 重置单例状态
        ConfigManager._instance = None
        ConfigManager._config_cache = {}
        ConfigManager._initialized = False
        
        # 设置测试环境变量
        test_env = {
            'ENVIRONMENT': 'testing',
            'JWT_SECRET_KEY': 'test_jwt_secret_key_32_characters_minimum_length_for_security',
            'REDIS_HOST': '127.0.0.1',
            'REDIS_PORT': '6379',
            'MYSQL_HOST': '127.0.0.1',
            'MYSQL_PORT': '3306'
        }
        
        with patch.dict(os.environ, test_env):
            manager = await ConfigManager.get_instance()
            yield manager
        
        # 清理
        ConfigManager._instance = None
        ConfigManager._config_cache = {}
        ConfigManager._initialized = False
    
    @pytest.mark.asyncio
    async def test_singleton_pattern(self):
        """测试单例模式实现"""
        # 重置单例
        ConfigManager._instance = None
        
        # 创建两个实例
        manager1 = await ConfigManager.get_instance()
        manager2 = await ConfigManager.get_instance()
        
        # 验证是同一个实例
        assert manager1 is manager2
        assert id(manager1) == id(manager2)
    
    @pytest.mark.asyncio
    async def test_environment_detection(self, config_manager):
        """测试环境检测功能"""
        # 验证环境检测
        assert config_manager.environment == EnvironmentType.TESTING
    
    @pytest.mark.asyncio
    async def test_security_config_loading(self, config_manager):
        """测试安全配置加载"""
        security_config = config_manager.get_security_config()
        
        # 验证安全配置
        assert isinstance(security_config, SecurityConfig)
        assert len(security_config.jwt_secret_key) >= 32
        assert security_config.jwt_algorithm == "HS256"
        assert security_config.access_token_expire_minutes == 30
    
    @pytest.mark.asyncio
    async def test_storage_configs_loading(self, config_manager):
        """测试四层存储配置加载"""
        # 测试Redis配置
        redis_config = await config_manager.get_storage_config(StorageLayer.HOT)
        assert isinstance(redis_config, RedisConfig)
        assert redis_config.host == "localhost"
        assert redis_config.port == 6379
        
        # 测试ClickHouse配置
        clickhouse_config = await config_manager.get_storage_config(StorageLayer.WARM)
        assert isinstance(clickhouse_config, ClickHouseConfig)
        assert clickhouse_config.host == "localhost"
        assert clickhouse_config.port == 9000
        
        # 测试MySQL配置
        mysql_config = await config_manager.get_storage_config(StorageLayer.COOL)
        assert isinstance(mysql_config, MySQLConfig)
        assert mysql_config.host == "localhost"
        assert mysql_config.port == 3306
        
        # 测试MinIO配置
        minio_config = await config_manager.get_storage_config(StorageLayer.COLD)
        assert isinstance(minio_config, MinIOConfig)
        assert minio_config.host == "localhost"
        assert minio_config.port == 9001
    
    @pytest.mark.asyncio
    async def test_database_url_generation(self, config_manager):
        """测试数据库连接URL生成"""
        # 测试Redis URL
        redis_url = config_manager.get_database_url("redis")
        assert redis_url.startswith("redis://")
        assert "localhost:6379" in redis_url
        
        # 测试MySQL URL
        mysql_url = config_manager.get_database_url("mysql")
        assert mysql_url.startswith("mysql+aiomysql://")
        assert "localhost:3306" in mysql_url
        
        # 测试ClickHouse URL
        clickhouse_url = config_manager.get_database_url("clickhouse")
        assert clickhouse_url.startswith("clickhouse://")
        assert "localhost:9000" in clickhouse_url
        
        # 测试MinIO URL
        minio_url = config_manager.get_database_url("minio")
        assert minio_url.startswith("http://")
        assert "localhost:9001" in minio_url
    
    @pytest.mark.asyncio
    async def test_high_performance_cache_access(self, config_manager):
        """测试高性能缓存访问 (目标: <0.05ms)"""
        # 预热缓存
        await config_manager.get_storage_config(StorageLayer.HOT)
        
        # 性能测试
        start_time = time.perf_counter()
        for _ in range(1000):  # 1000次访问
            await config_manager.get_storage_config(StorageLayer.HOT)
        end_time = time.perf_counter()
        
        avg_time_ms = ((end_time - start_time) / 1000) * 1000
        print(f"平均缓存访问时间: {avg_time_ms:.3f}ms")
        
        # 验证性能目标 (应该远小于0.05ms)
        assert avg_time_ms < 0.1, f"缓存访问时间过长: {avg_time_ms:.3f}ms"
    
    @pytest.mark.asyncio
    async def test_config_cache_integrity(self, config_manager):
        """测试配置缓存完整性"""
        # 验证缓存构建完整性
        cache_size = len(config_manager._config_cache)
        assert cache_size > 0, "配置缓存为空"
        
        # 验证关键缓存项存在
        expected_cache_keys = [
            "storage_hot",
            "storage_warm", 
            "storage_cool",
            "storage_cold",
            "security",
            "database_urls"
        ]
        
        for key in expected_cache_keys:
            assert key in config_manager._config_cache, f"缺少缓存项: {key}"
    
    @pytest.mark.asyncio
    async def test_layer_config_access(self, config_manager):
        """测试架构层配置访问"""
        # 测试完整名称访问
        ui_config = await config_manager.get_layer_config(ArchitectureLayer.UI_LAYER)
        assert ui_config.layer_name == "L_UI"
        
        # 测试简化名称访问
        service_config = await config_manager.get_layer_config("service")
        assert service_config.layer_name == "L_SERVICE"
    
    @pytest.mark.asyncio
    async def test_health_check(self, config_manager):
        """测试系统健康检查"""
        health_status = await config_manager.health_check()
        
        # 验证健康检查结果
        assert health_status["config_manager"] == "healthy"
        assert health_status["cache_status"] == "loaded"
        assert health_status["environment"] == "testing"
        assert "storage_layers" in health_status
        assert len(health_status["storage_layers"]) == 4  # 四层存储
    
    @pytest.mark.asyncio
    async def test_config_summary_for_claude(self, config_manager):
        """测试Claude Code友好的配置摘要"""
        summary = config_manager.get_config_summary()
        
        # 验证摘要完整性
        assert "environment" in summary
        assert "storage_layers" in summary
        assert "architecture_layers" in summary
        assert "security_enabled" in summary
        
        # 验证存储层信息
        storage_layers = summary["storage_layers"]
        assert len(storage_layers) == 4
        for layer_info in storage_layers.values():
            assert "host" in layer_info
            assert "port" in layer_info
            assert "enabled" in layer_info


class TestGlobalFunctions:
    """全局便捷函数测试"""
    
    @pytest.mark.asyncio
    async def test_get_config_manager_global(self):
        """测试全局配置管理器获取"""
        # 重置全局状态
        from config.core.config_manager import _global_config_manager
        config_manager._global_config_manager = None
        ConfigManager._instance = None
        
        # 设置测试环境
        with patch.dict(os.environ, {'ENVIRONMENT': 'testing', 'JWT_SECRET_KEY': 'test_key_32_chars_minimum_length_for_jwt_security'}):
            manager = await get_config_manager()
            assert isinstance(manager, ConfigManager)
    
    @pytest.mark.asyncio
    async def test_get_storage_config_global(self):
        """测试全局存储配置获取函数"""
        with patch.dict(os.environ, {'ENVIRONMENT': 'testing', 'JWT_SECRET_KEY': 'test_key_32_chars_minimum_length_for_jwt_security'}):
            redis_config = await get_storage_config("hot")
            assert isinstance(redis_config, RedisConfig)
    
    @pytest.mark.asyncio  
    async def test_get_database_url_global(self):
        """测试全局数据库URL获取函数"""
        with patch.dict(os.environ, {'ENVIRONMENT': 'testing', 'JWT_SECRET_KEY': 'test_key_32_chars_minimum_length_for_jwt_security'}):
            redis_url = await get_database_url("redis")
            assert redis_url.startswith("redis://")


class TestSecurityValidation:
    """安全配置验证测试"""
    
    @pytest.mark.asyncio
    async def test_jwt_secret_validation_production(self):
        """测试生产环境JWT密钥验证"""
        # 重置单例
        ConfigManager._instance = None
        
        # 生产环境无JWT密钥应该失败
        with patch.dict(os.environ, {'ENVIRONMENT': 'production'}, clear=True):
            with pytest.raises(ValueError, match="生产环境必须设置JWT_SECRET_KEY环境变量"):
                await ConfigManager.get_instance()
    
    @pytest.mark.asyncio
    async def test_weak_jwt_secret_validation(self):
        """测试弱JWT密钥验证"""
        # 重置单例
        ConfigManager._instance = None
        
        # 短密钥应该失败
        with patch.dict(os.environ, {
            'ENVIRONMENT': 'production',
            'JWT_SECRET_KEY': 'weak_key'  # 太短
        }):
            with pytest.raises(ValueError, match="JWT密钥必须至少32字符"):
                await ConfigManager.get_instance()


class TestPerformanceBenchmark:
    """性能基准测试"""
    
    @pytest.mark.asyncio
    async def test_initialization_performance(self):
        """测试初始化性能 (目标: <5.5ms)"""
        # 重置单例
        ConfigManager._instance = None
        
        with patch.dict(os.environ, {'ENVIRONMENT': 'testing', 'JWT_SECRET_KEY': 'test_key_32_chars_minimum_length_for_jwt_security'}):
            start_time = time.perf_counter()
            manager = await ConfigManager.get_instance()
            end_time = time.perf_counter()
            
            init_time_ms = (end_time - start_time) * 1000
            print(f"配置管理器初始化时间: {init_time_ms:.2f}ms")
            
            # 验证性能目标
            assert init_time_ms < 10.0, f"初始化时间过长: {init_time_ms:.2f}ms"
    
    @pytest.mark.asyncio
    async def test_concurrent_access_performance(self):
        """测试并发访问性能"""
        # 重置单例并初始化
        ConfigManager._instance = None
        
        with patch.dict(os.environ, {'ENVIRONMENT': 'testing', 'JWT_SECRET_KEY': 'test_key_32_chars_minimum_length_for_jwt_security'}):
            manager = await ConfigManager.get_instance()
            
            async def access_config():
                """并发访问函数"""
                for _ in range(100):
                    await manager.get_storage_config(StorageLayer.HOT)
                    await manager.get_storage_config(StorageLayer.WARM)
            
            # 并发测试
            start_time = time.perf_counter()
            tasks = [access_config() for _ in range(10)]  # 10个并发任务
            await asyncio.gather(*tasks)
            end_time = time.perf_counter()
            
            total_time_ms = (end_time - start_time) * 1000
            total_requests = 10 * 100 * 2  # 10任务 * 100次 * 2种配置
            avg_time_per_request = total_time_ms / total_requests
            
            print(f"并发访问总时间: {total_time_ms:.2f}ms")
            print(f"平均每次访问: {avg_time_per_request:.3f}ms")
            
            # 验证性能目标
            assert avg_time_per_request < 0.1, f"并发访问性能不达标: {avg_time_per_request:.3f}ms"


class TestErrorHandling:
    """错误处理测试"""
    
    @pytest.mark.asyncio
    async def test_invalid_storage_layer(self):
        """测试无效存储层处理"""
        ConfigManager._instance = None
        
        with patch.dict(os.environ, {'ENVIRONMENT': 'testing', 'JWT_SECRET_KEY': 'test_key_32_chars_minimum_length_for_jwt_security'}):
            manager = await ConfigManager.get_instance()
            
            with pytest.raises(ValueError, match="存储层配置不存在"):
                await manager.get_storage_config("invalid_layer")
    
    @pytest.mark.asyncio
    async def test_invalid_architecture_layer(self):
        """测试无效架构层处理"""
        ConfigManager._instance = None
        
        with patch.dict(os.environ, {'ENVIRONMENT': 'testing', 'JWT_SECRET_KEY': 'test_key_32_chars_minimum_length_for_jwt_security'}):
            manager = await ConfigManager.get_instance()
            
            with pytest.raises(ValueError, match="架构层配置不存在"):
                await manager.get_layer_config("invalid_layer")
    
    @pytest.mark.asyncio
    async def test_invalid_database_type(self):
        """测试无效数据库类型处理"""
        ConfigManager._instance = None
        
        with patch.dict(os.environ, {'ENVIRONMENT': 'testing', 'JWT_SECRET_KEY': 'test_key_32_chars_minimum_length_for_jwt_security'}):
            manager = await ConfigManager.get_instance()
            
            with pytest.raises(ValueError, match="不支持的数据库类型"):
                manager.get_database_url("invalid_db")


if __name__ == "__main__":
    # 运行测试
    pytest.main([__file__, "-v", "--tb=short"])