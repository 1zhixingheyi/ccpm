#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: test_configuration_manager.py
Author: lianghuakaifa_v2 配置迁移系统
Created: 2025-08-31
Version: v1.0

Description:
    存储层统一配置适配器测试
    验证配置统一后各存储层的连接和功能正常性

Test Coverage:
    - 四层存储配置获取测试
    - 配置验证机制测试
    - 环境变量回退机制测试
    - 异步和同步API测试
    - 连接URL生成测试
"""

import asyncio
import logging
import os
import sys
from pathlib import Path
from typing import Any, Dict

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

# 配置日志
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# 导入统一配置适配器
from config.configuration_manager import (
    get_clickhouse_config,
    get_minio_config,
    get_mysql_config,
    get_redis_config,
    get_unified_config,  # 统一获取所有配置
    get_config_async,  # 按类型获取单项配置
    print_config_summary,
    validate_all_configs,
)


class TestUnifiedStorageConfigAdapter:
    """统一存储配置适配器测试套件"""

    def test_redis_config_sync(self):
        """测试Redis配置同步获取"""
        logger.info("🧪 测试Redis配置同步获取")

        config = get_redis_config()

        assert isinstance(config, dict)
        assert "host" in config
        assert "port" in config
        assert config["host"] == "localhost"
        assert int(config["port"]) == 6379

        logger.info(f"✅ Redis配置获取成功: {config['host']}:{config['port']}")

    def test_mysql_config_sync(self):
        """测试MySQL配置同步获取"""
        logger.info("🧪 测试MySQL配置同步获取")

        config = get_mysql_config()

        assert isinstance(config, dict)
        assert "host" in config
        assert "port" in config
        assert "database" in config
        assert config["host"] == "localhost"
        assert int(config["port"]) == 3306
        assert config["database"] == "lianghua_mysql"

        logger.info(
            f"✅ MySQL配置获取成功: {config['host']}:{config['port']}/{config['database']}"
        )

    def test_clickhouse_config_sync(self):
        """测试ClickHouse配置同步获取"""
        logger.info("🧪 测试ClickHouse配置同步获取")

        config = get_clickhouse_config()

        assert isinstance(config, dict)
        assert "host" in config
        assert "port" in config
        assert "tcp_port" in config
        assert "database" in config
        assert config["host"] == "localhost"
        assert int(config["port"]) == 8123  # HTTP端口（统一默认）
        assert int(config["tcp_port"]) == 9000  # TCP端口
        assert config["database"] == "lianghua_clickhouse"

        logger.info(
            f"✅ ClickHouse配置获取成功: {config['host']}:{config['port']}/{config['database']}"
        )

    def test_minio_config_sync(self):
        """测试MinIO配置同步获取"""
        logger.info("🧪 测试MinIO配置同步获取")

        config = get_minio_config()

        assert isinstance(config, dict)
        assert "host" in config
        assert "port" in config
        assert "bucket" in config
        assert config["host"] == "localhost"
        assert int(config["port"]) == 9001
        assert config["bucket"] == "lianghua-minio"

        logger.info(
            f"✅ MinIO配置获取成功: {config['host']}:{config['port']}/{config['bucket']}"
        )

    async def test_async_config_apis(self):
        """测试异步配置API"""
        logger.info("🧪 测试异步配置API")

        # 测试统一配置获取（使用新的统一接口）
        unified_config = get_unified_config().get("storage", {})
        assert isinstance(unified_config, dict)
        assert "redis" in unified_config
        assert "mysql" in unified_config
        assert "clickhouse" in unified_config
        assert "minio" in unified_config

        # 测试单个存储类型异步获取
        redis_config = get_config_async("storage", "redis")
        assert isinstance(redis_config, dict)
        assert redis_config["host"] == "localhost"

        mysql_config = get_config_async("storage", "mysql")
        assert isinstance(mysql_config, dict)
        assert mysql_config["database"] == "lianghua_mysql"

        logger.info("✅ 异步配置API测试通过")

    def test_config_validation(self):
        """测试配置验证功能"""
        logger.info("🧪 测试配置验证功能")

        # 仅校验存储子集
        validation_results = validate_all_configs().get("storage", {})

        assert isinstance(validation_results, dict)
        assert "redis" in validation_results
        assert "mysql" in validation_results
        assert "clickhouse" in validation_results
        assert "minio" in validation_results

        for storage_type, is_valid in validation_results.items():
            logger.info(
                f"📊 {storage_type.upper()}: {'✅ 有效' if is_valid else '❌ 无效'}"
            )

    def test_connection_url_generation(self):
        """测试连接URL生成 - 使用新的连接管理器"""
        logger.info("🧪 测试连接URL生成")

        # 导入新的连接管理器
        from shared.connection_managers import (
            ClickHouseConnectionManager,
            MinIOConnectionManager,
            MySQLConnectionManager,
            RedisConnectionManager,
        )

        # Redis连接URL
        redis_config = get_redis_config()
        redis_manager = RedisConnectionManager(redis_config)
        redis_url = redis_manager.build_connection_url()
        assert redis_url.startswith("redis://")
        logger.info(f"📡 Redis连接URL: {redis_url}")

        # MySQL连接URL
        mysql_config = get_mysql_config()
        mysql_manager = MySQLConnectionManager(mysql_config)
        mysql_url = mysql_manager.build_connection_url()
        assert mysql_url.startswith("mysql://")
        assert "lianghua_mysql" in mysql_url
        logger.info(f"📡 MySQL连接URL: {mysql_url}")

        # ClickHouse连接URL
        clickhouse_config = get_clickhouse_config()
        clickhouse_manager = ClickHouseConnectionManager(clickhouse_config)
        clickhouse_url = clickhouse_manager.build_connection_url()
        assert clickhouse_url.startswith("http://")  # HTTP连接
        logger.info(f"📡 ClickHouse连接URL: {clickhouse_url}")

        # MinIO连接URL
        minio_config = get_minio_config()
        minio_manager = MinIOConnectionManager(minio_config)
        minio_url = minio_manager.build_connection_url()
        assert "localhost:" in minio_url
        logger.info(f"📡 MinIO连接URL: {minio_url}")

    def test_error_handling(self):
        """测试错误处理"""
        logger.info("🧪 测试错误处理")

        # 测试不支持的存储类型
        # 测试连接管理器错误处理
        from shared.connection_managers import create_connection_manager

        try:
            create_connection_manager("unsupported_storage", {})
            assert False, "应该抛出ValueError异常"
        except ValueError as e:
            assert "不支持的存储类型" in str(e)
            logger.info("✅ 错误处理测试通过: 不支持的存储类型检测正常")


def run_integration_tests():
    """运行集成测试"""
    logger.info("🚀 开始运行统一配置适配器集成测试")
    logger.info("=" * 60)

    test_suite = TestUnifiedStorageConfigAdapter()

    try:
        # 同步测试
        test_suite.test_redis_config_sync()
        test_suite.test_mysql_config_sync()
        test_suite.test_clickhouse_config_sync()
        test_suite.test_minio_config_sync()
        test_suite.test_config_validation()
        test_suite.test_connection_url_generation()
        test_suite.test_error_handling()

        # 异步测试
        asyncio.run(test_suite.test_async_config_apis())

        logger.info("=" * 60)
        logger.info("🎉 所有测试通过！统一配置适配器工作正常")

        # 打印配置摘要（容错）
        logger.info("\n📊 存储配置摘要:")
        try:
            print_config_summary()
        except Exception as e:
            logger.warning(f"打印配置摘要时出现问题: {e}")

        return True

    except Exception as e:
        logger.error(f"❌ 测试失败: {e}")
        import traceback

        traceback.print_exc()
        return False


if __name__ == "__main__":
    """直接运行测试"""
    success = run_integration_tests()
    sys.exit(0 if success else 1)
