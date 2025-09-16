"""
pytest配置文件和通用测试fixtures

File Version: v1.0  
Created Date: 2025-08-29
Author: 测试框架专家
Purpose: 提供统一的测试配置和fixtures
Dependencies: pytest, pytest-asyncio
"""

import asyncio
import os
import sys
import tempfile
import pytest
from pathlib import Path
from typing import AsyncGenerator, Generator
from unittest.mock import Mock, AsyncMock

# 添加项目路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# 测试环境变量
os.environ.update({
    'TESTING': '1',
    'LOG_LEVEL': 'DEBUG',
    'DATABASE_URL': 'sqlite:///./test.db',
    'REDIS_URL': 'redis://localhost:6379/15',  # 测试专用数据库
})

@pytest.fixture(scope="session")
def event_loop():
    """创建事件循环"""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
    yield loop
    loop.close()

@pytest.fixture
def temp_dir() -> Generator[Path, None, None]:
    """临时目录fixture"""
    with tempfile.TemporaryDirectory() as temp_path:
        yield Path(temp_path)

@pytest.fixture
def mock_config():
    """模拟配置数据"""
    return {
        'database': {
            'mysql': {
                'host': 'localhost',
                'port': 3306,
                'user': 'test_user',
                'password': 'test_password',
                'database': 'test_db'
            },
            'redis': {
                'host': 'localhost', 
                'port': 6379,
                'db': 15
            }
        },
        'logging': {
            'level': 'DEBUG',
            'format': 'json'
        }
    }

@pytest.fixture
def mock_mysql_connection():
    """模拟MySQL连接"""
    mock_conn = AsyncMock()
    mock_cursor = AsyncMock()
    mock_conn.cursor.return_value.__aenter__ = AsyncMock(return_value=mock_cursor)
    mock_conn.cursor.return_value.__aexit__ = AsyncMock(return_value=None)
    return mock_conn

@pytest.fixture
def mock_redis_connection():
    """模拟Redis连接"""
    mock_redis = AsyncMock()
    mock_redis.ping.return_value = True
    mock_redis.get.return_value = None
    mock_redis.set.return_value = True
    return mock_redis

@pytest.fixture
def mock_storage_service():
    """模拟存储服务"""
    service = Mock()
    service.health_check = AsyncMock(return_value=True)
    service.route_request = AsyncMock()
    return service

@pytest.fixture
def sample_market_data():
    """示例市场数据"""
    return {
        'symbol': '000001.SZ',
        'datetime': '2025-08-29 09:30:00',
        'open': 10.50,
        'high': 10.80,
        'low': 10.40,
        'close': 10.75,
        'volume': 1000000,
        'amount': 10750000.0
    }

@pytest.fixture
def sample_strategy_config():
    """示例策略配置"""
    return {
        'name': 'test_strategy',
        'type': 'czsc',
        'parameters': {
            'symbol': '000001.SZ',
            'timeframe': '1d',
            'lookback': 20
        },
        'risk_management': {
            'max_position_size': 0.1,
            'stop_loss': 0.05
        }
    }

@pytest.fixture
async def async_test_client():
    """异步测试客户端"""
    # 这里可以创建FastAPI测试客户端
    # 暂时返回Mock对象
    client = AsyncMock()
    yield client

@pytest.fixture(autouse=True)
def reset_logging():
    """重置日志配置"""
    # 清理可能存在的日志handlers
    import logging
    root_logger = logging.getLogger()
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

# 测试标记配置
def pytest_configure(config):
    """pytest配置"""
    config.addinivalue_line(
        "markers", "slow: marks tests as slow (deselect with '-m \"not slow\"')"
    )
    config.addinivalue_line(
        "markers", "integration: marks tests as integration tests"
    )
    config.addinivalue_line(
        "markers", "unit: marks tests as unit tests"
    )
    config.addinivalue_line(
        "markers", "database: marks tests that require database"
    )
    config.addinivalue_line(
        "markers", "performance: marks tests as performance tests"
    )
    config.addinivalue_line(
        "markers", "benchmark: marks tests as benchmark tests"
    )

def pytest_collection_modifyitems(config, items):
    """修改测试收集"""
    for item in items:
        # 为集成测试添加标记
        if "integration" in item.nodeid:
            item.add_marker(pytest.mark.integration)
        # 为单元测试添加标记    
        elif "unit" in item.nodeid:
            item.add_marker(pytest.mark.unit)
        
        # 检查是否需要数据库
        if any(keyword in item.name.lower() for keyword in ['mysql', 'redis', 'clickhouse', 'database']):
            item.add_marker(pytest.mark.database)

# Skip decorators for missing dependencies
def skip_if_no_database(database_type: str):
    """如果缺少数据库则跳过测试"""
    def decorator(test_func):
        try:
            if database_type == 'mysql':
                import aiomysql
            elif database_type == 'redis':
                import redis.asyncio
            elif database_type == 'clickhouse':
                import clickhouse_driver
            elif database_type == 'minio':
                import minio
            return test_func
        except ImportError:
            return pytest.mark.skip(f"需要{database_type}相关依赖")(test_func)
    return decorator