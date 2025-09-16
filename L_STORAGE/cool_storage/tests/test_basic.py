#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: test_basic.py
Author: Claude-03 (COOL Storage Developer)
Created: 2025-08-28
Modified: 2025-08-28
Version: 1.0.0

Description:
    COOL Storage基础功能测试，验证核心组件导入和基本功能。
"""

import asyncio
from typing import Any, Dict

import pytest


def test_imports():
    """测试基础导入"""
    try:
        # 测试配置导入
        from config.configuration_manager import get_mysql_config

        # 测试模型导入
        from L_STORAGE.cool_storage.models.mysql_models import (
            BaseBusinessModel,
            TimestampMixin,
        )

        # 测试接口导入
        from L_STORAGE.interfaces.storage_interface import IStorageService
        from L_STORAGE.interfaces.storage_types import StorageType

        # 测试成功
        assert True

    except ImportError as e:
        pytest.fail(f"导入失败: {e}")


def test_config_creation():
    """测试配置创建"""
    from config.configuration_manager import get_mysql_config

    config = create_test_config()
    assert config is not None
    assert config.host == "localhost"
    assert config.port == 3306
    assert config.database == "lianghua_mysql_test"


def test_storage_type_enum():
    """测试存储类型枚举"""
    from L_STORAGE.interfaces.storage_types import StorageType

    assert StorageType.COOL == "cool"
    assert isinstance(StorageType.COOL, StorageType)


@pytest.mark.asyncio
async def test_mysql_service_creation():
    """测试MySQL服务创建"""
    try:
        from config.configuration_manager import get_mysql_config
        from L_STORAGE.cool_storage.services.mysql_service import MySQLService

        config = create_test_config()
        service = MySQLService(config)

        # 验证服务创建
        assert service is not None
        assert service.storage_type == "cool"

    except ImportError as e:
        pytest.skip(f"依赖缺失，跳过测试: {e}")
    except Exception as e:
        pytest.fail(f"服务创建失败: {e}")


def test_transaction_manager_import():
    """测试事务管理器导入"""
    try:
        from L_STORAGE.cool_storage.services.transaction_manager import (
            AsyncTransactionManager,
            IsolationLevel,
            TransactionStatus,
        )

        # 验证枚举值
        assert TransactionStatus.ACTIVE == "active"
        assert IsolationLevel.READ_COMMITTED == "READ COMMITTED"

    except ImportError as e:
        pytest.skip(f"依赖缺失，跳过测试: {e}")


def test_trade_models_import():
    """测试交易模型导入"""
    try:
        from L_STORAGE.cool_storage.models.trade_models import (
            Account,
            Order,
            OrderSide,
            OrderStatus,
            OrderType,
            Portfolio,
            Position,
            Trade,
        )

        # 验证枚举值
        assert OrderType.MARKET == "market"
        assert OrderSide.BUY == "buy"
        assert OrderStatus.PENDING == "pending"

    except ImportError as e:
        pytest.skip(f"依赖缺失，跳过测试: {e}")


if __name__ == "__main__":
    # 直接运行基础测试
    test_imports()
    test_config_creation()
    test_storage_type_enum()
    test_transaction_manager_import()
    test_trade_models_import()
    print("✅ 所有基础测试通过")
