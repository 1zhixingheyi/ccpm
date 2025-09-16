"""
服务配置管理

提供统一的服务配置接口，适配融合系统的服务层配置需求
"""

from typing import Dict, Any, Optional
import os
from pathlib import Path


# 默认配置
DEFAULT_CONFIGS = {
    "market_data": {
        "data_sources": {
            "tushare": {
                "token": os.getenv("TUSHARE_TOKEN", ""),
                "timeout": 30,
                "max_retries": 3
            },
            "akshare": {
                "enabled": True,
                "timeout": 15,
                "max_retries": 2
            },
            "qmt": {
                "enabled": True,
                "timeout": 10,
                "max_retries": 3
            }
        },
        "storage": {
            "redis": {
                "host": os.getenv("REDIS_HOST", "localhost"),
                "port": int(os.getenv("REDIS_PORT", "6379")),
                "password": os.getenv("REDIS_PASSWORD", ""),
                "db": int(os.getenv("REDIS_DB", "0"))
            },
            "mysql": {
                "host": os.getenv("MYSQL_HOST", "localhost"),
                "port": int(os.getenv("MYSQL_PORT", "3306")),
                "user": os.getenv("MYSQL_USER", "root"),
                "password": os.getenv("MYSQL_PASSWORD", "860721"),
                "database": os.getenv("MYSQL_DATABASE", "lianghua_mysql")
            },
            "clickhouse": {
                "host": os.getenv("CLICKHOUSE_HOST", "127.0.0.1"),
                "port": int(os.getenv("CLICKHOUSE_PORT", "9000")),
                "user": os.getenv("CLICKHOUSE_USER", "default"),
                "password": os.getenv("CLICKHOUSE_PASSWORD", "860721"),
                "database": os.getenv("CLICKHOUSE_DATABASE", "lianghua_clickhouse")
            },
            "minio": {
                "endpoint": os.getenv("MINIO_ENDPOINT", "localhost:9001"),
                "access_key": os.getenv("MINIO_ACCESS_KEY", "lianghua_minio"),
                "secret_key": os.getenv("MINIO_SECRET_KEY", "liuyan860721"),
                "bucket_name": os.getenv("MINIO_BUCKET", "lianghua-minio")
            }
        },
        "cache": {
            "default_ttl": 3600,
            "hot_ttl": 60,
            "warm_ttl": 3600,
            "cool_ttl": 86400
        },
        "routing": {
            "hot_threshold_minutes": 5,
            "warm_threshold_hours": 24,
            "cool_threshold_days": 30
        }
    },
    "risk_management": {
        "limits": {
            "max_position_size": 0.1,
            "max_daily_loss": 0.05,
            "max_drawdown": 0.2
        }
    },
    "portfolio": {
        "rebalancing": {
            "frequency": "daily",
            "threshold": 0.05
        }
    }
}


def get_service_config(service_name: str) -> Dict[str, Any]:
    """
    获取指定服务的配置
    
    Args:
        service_name: 服务名称 (如 'market_data', 'risk_management')
        
    Returns:
        服务配置字典
    """
    try:
        # 优先尝试从configuration_manager获取配置
        from .configuration_manager import get_redis_config, get_mysql_config
        
        if service_name == "market_data":
            # 组合从configuration_manager获取的配置
            config = DEFAULT_CONFIGS[service_name].copy()
            
            try:
                redis_config = get_redis_config()
                if redis_config:
                    config["storage"]["redis"] = redis_config
            except:
                pass
                
            try:
                mysql_config = get_mysql_config()
                if mysql_config:
                    config["storage"]["mysql"] = mysql_config
            except:
                pass
                
            return config
            
    except ImportError:
        # 如果无法导入configuration_manager，使用默认配置
        pass
    
    # 返回默认配置
    return DEFAULT_CONFIGS.get(service_name, {})


def get_redis_config() -> Dict[str, Any]:
    """获取Redis配置"""
    try:
        from .configuration_manager import get_redis_config as get_redis
        return get_redis()
    except ImportError:
        return DEFAULT_CONFIGS["market_data"]["storage"]["redis"]


def get_mysql_config() -> Dict[str, Any]:
    """获取MySQL配置"""
    try:
        from .configuration_manager import get_mysql_config as get_mysql
        return get_mysql()
    except ImportError:
        return DEFAULT_CONFIGS["market_data"]["storage"]["mysql"]


def get_clickhouse_config() -> Dict[str, Any]:
    """获取ClickHouse配置"""
    try:
        from .configuration_manager import get_clickhouse_config as get_clickhouse
        return get_clickhouse()
    except ImportError:
        return DEFAULT_CONFIGS["market_data"]["storage"]["clickhouse"]


def get_minio_config() -> Dict[str, Any]:
    """获取MinIO配置"""
    try:
        from .configuration_manager import get_minio_config as get_minio
        return get_minio()
    except ImportError:
        return DEFAULT_CONFIGS["market_data"]["storage"]["minio"]


def load_env_file(env_file: str = ".env") -> None:
    """加载环境变量文件"""
    env_path = Path(env_file)
    if env_path.exists():
        with open(env_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ.setdefault(key.strip(), value.strip())


# 自动加载.env文件
load_env_file()
load_env_file(".env.local")  # 本地覆盖配置


if __name__ == "__main__":
    # 测试配置加载
    print("测试服务配置加载:")
    
    market_config = get_service_config("market_data")
    print(f"市场数据配置: {len(market_config)} 个配置项")
    
    redis_config = get_redis_config()
    print(f"Redis配置: {redis_config}")
    
    mysql_config = get_mysql_config()
    print(f"MySQL配置: {mysql_config}")
