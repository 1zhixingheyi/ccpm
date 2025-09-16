#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-29
Last Modified: 2025-08-29
Author: Claude-21 (兼职Claude-01 Redis专家)
Purpose: 存储路由策略模块 - 四层存储智能路由策略集合
Dependencies: time_based_strategy, size_based_strategy, access_based_strategy
Status: Production

Description:
    存储路由策略模块统一导出接口，提供时间策略、大小策略、
    访问模式策略等多种智能路由策略，基于Redis专家经验优化
    实时数据路由性能。

Change History:
- v1.0 (2025-08-29): 初始版本，多策略路由架构实现
"""

import logging
from typing import Dict, List, Type

# 导入策略接口
from L_STORAGE.storage_router.interfaces.routing_interface import IRoutingStrategy

# 导入策略配置模型
from L_STORAGE.storage_router.models.strategy_models import (
    AccessBasedConfiguration,
    SizeBasedConfiguration,
    TimeBasedConfiguration,
)
from L_STORAGE.storage_router.strategies.access_based_strategy import (
    AccessBasedRoutingStrategy,
    AccessMetrics,
    AccessPattern,
    AccessType,
)
from L_STORAGE.storage_router.strategies.size_based_strategy import (
    DataSizeCategory,
    SizeBasedMetrics,
    SizeBasedRoutingStrategy,
)

# 导入具体策略实现
from L_STORAGE.storage_router.strategies.time_based_strategy import (
    TimeBasedMetrics,
    TimeBasedRoutingStrategy,
    TimeWindow,
)

# 创建短名称别名以便于导入
TimeBasedStrategy = TimeBasedRoutingStrategy
SizeBasedStrategy = SizeBasedRoutingStrategy
AccessBasedStrategy = AccessBasedRoutingStrategy

__all__ = [
    # 策略类（完整名称）
    "TimeBasedRoutingStrategy",
    "SizeBasedRoutingStrategy",
    "AccessBasedRoutingStrategy",
    # 策略类（简短别名）
    "TimeBasedStrategy",
    "SizeBasedStrategy",
    "AccessBasedStrategy",
    # 枚举类型
    "TimeWindow",
    "DataSizeCategory",
    "AccessPattern",
    "AccessType",
    # 度量类型
    "TimeBasedMetrics",
    "SizeBasedMetrics",
    "AccessMetrics",
    # 配置类型
    "TimeBasedConfiguration",
    "SizeBasedConfiguration",
    "AccessBasedConfiguration",
    # 工厂函数
    "create_strategy",
    "get_available_strategies",
    "create_default_strategy_config",
]

# 版本信息
__version__ = "1.0.0"
__author__ = "Claude-21 (兼职Claude-01 Redis专家)"

# 日志配置
logger = logging.getLogger(__name__)

# 策略注册表 - 基于Redis专家经验的策略优先级
STRATEGY_REGISTRY: Dict[str, Type[IRoutingStrategy]] = {
    "time_based": TimeBasedRoutingStrategy,
    "size_based": SizeBasedRoutingStrategy,
    "access_based": AccessBasedRoutingStrategy,
}

# 策略优先级配置 - Redis专家建议的策略组合权重
DEFAULT_STRATEGY_PRIORITIES = {
    "access_based": 0.4,  # 40% - 访问模式最重要，Redis专家经验
    "time_based": 0.35,  # 35% - 时间特征次重要，实时数据优化
    "size_based": 0.25,  # 25% - 大小特征辅助，Redis内存优化考虑
}


def create_strategy(strategy_type: str, config: Dict = None) -> IRoutingStrategy:
    """
    创建指定类型的路由策略

    Args:
        strategy_type: 策略类型 ('time_based', 'size_based', 'access_based')
        config: 策略配置参数

    Returns:
        IRoutingStrategy: 路由策略实例

    Raises:
        ValueError: 不支持的策略类型
        TypeError: 配置参数错误
    """
    if strategy_type not in STRATEGY_REGISTRY:
        available_types = list(STRATEGY_REGISTRY.keys())
        raise ValueError(
            f"不支持的策略类型: {strategy_type}. " f"支持的类型: {available_types}"
        )

    strategy_class = STRATEGY_REGISTRY[strategy_type]
    config = config or {}

    try:
        # 根据策略类型创建相应的配置对象
        if strategy_type == "time_based":
            config_obj = TimeBasedConfiguration(**config)
        elif strategy_type == "size_based":
            config_obj = SizeBasedConfiguration(**config)
        elif strategy_type == "access_based":
            config_obj = AccessBasedConfiguration(**config)
        else:
            raise ValueError(f"未知策略类型: {strategy_type}")

        # 创建策略实例
        strategy = strategy_class(config_obj)
        logger.info(f"成功创建 {strategy_type} 路由策略")
        return strategy

    except Exception as e:
        logger.error(f"创建 {strategy_type} 路由策略失败: {e}")
        raise TypeError(f"策略配置错误: {e}") from e


def get_available_strategies() -> List[str]:
    """
    获取所有可用的路由策略类型

    Returns:
        List[str]: 可用策略类型列表
    """
    return list(STRATEGY_REGISTRY.keys())


def create_default_strategy_config(strategy_type: str) -> Dict:
    """
    创建指定策略类型的默认配置

    Args:
        strategy_type: 策略类型

    Returns:
        Dict: 默认配置参数
    """
    default_configs = {
        "time_based": {
            "enable_real_time_optimization": True,
            "hot_data_threshold_hours": 1.0,
            "warm_data_threshold_days": 7.0,
            "cool_data_threshold_months": 1.0,
            "time_decay_factor": 0.8,
            "peak_hours": [9, 10, 11, 13, 14, 15],  # 交易时段
            "enable_time_series_optimization": True,
        },
        "size_based": {
            "small_file_threshold_mb": 1.0,
            "large_file_threshold_mb": 100.0,
            "huge_file_threshold_gb": 1.0,
            "compression_enabled": True,
            "cost_optimization_enabled": True,
            "small_file_optimization": True,  # Redis小文件优化
            "large_file_handling": True,
            "enable_streaming": True,
        },
        "access_based": {
            "high_frequency_threshold": 100,  # 每小时100次为高频
            "burst_detection_enabled": True,
            "cache_optimization_enabled": True,
            "concurrent_access_threshold": 50,
            "burst_optimization": True,  # Redis突发优化
            "high_frequency_optimization": True,  # 高频访问优化
            "read_optimization": True,
        },
    }

    return default_configs.get(strategy_type, {})


def create_multi_strategy_router(
    strategy_configs: Dict[str, Dict] = None, strategy_weights: Dict[str, float] = None
) -> List[IRoutingStrategy]:
    """
    创建多策略路由器组合

    基于Redis专家经验，推荐使用多策略组合以获得最佳路由效果。

    Args:
        strategy_configs: 各策略的配置参数
        strategy_weights: 各策略的权重配置

    Returns:
        List[IRoutingStrategy]: 策略列表
    """
    strategy_configs = strategy_configs or {}
    strategy_weights = strategy_weights or DEFAULT_STRATEGY_PRIORITIES

    strategies = []

    # 按权重排序创建策略
    sorted_strategies = sorted(
        strategy_weights.items(), key=lambda x: x[1], reverse=True
    )

    for strategy_type, weight in sorted_strategies:
        if strategy_type in STRATEGY_REGISTRY:
            config = strategy_configs.get(
                strategy_type, create_default_strategy_config(strategy_type)
            )

            try:
                strategy = create_strategy(strategy_type, config)
                strategies.append(strategy)
                logger.info(f"添加 {strategy_type} 策略，权重: {weight}")
            except Exception as e:
                logger.warning(f"跳过 {strategy_type} 策略创建失败: {e}")

    logger.info(f"创建多策略路由器完成，包含 {len(strategies)} 个策略")
    return strategies


def validate_strategy_config(strategy_type: str, config: Dict) -> bool:
    """
    验证策略配置的有效性

    Args:
        strategy_type: 策略类型
        config: 配置参数

    Returns:
        bool: 配置是否有效
    """
    try:
        # 尝试创建配置对象来验证
        if strategy_type == "time_based":
            TimeBasedConfiguration(**config)
        elif strategy_type == "size_based":
            SizeBasedConfiguration(**config)
        elif strategy_type == "access_based":
            AccessBasedConfiguration(**config)
        else:
            return False

        return True

    except Exception as e:
        logger.error(f"策略配置验证失败: {e}")
        return False


# 模块初始化日志
logger.info("存储路由策略模块已加载")
logger.info(f"可用策略: {list(STRATEGY_REGISTRY.keys())}")
logger.info(f"基于Redis专家经验的推荐权重: {DEFAULT_STRATEGY_PRIORITIES}")


# === 模块文档和使用示例 ===

"""
存储路由策略模块使用示例：

1. 创建单个策略：
```python
from storage_router.strategies import create_strategy

# 创建时间策略
time_strategy = create_strategy('time_based', {
    'enable_real_time_optimization': True,
    'hot_data_threshold_hours': 2.0
})

# 创建大小策略  
size_strategy = create_strategy('size_based', {
    'small_file_optimization': True,
    'compression_enabled': True
})

# 创建访问模式策略
access_strategy = create_strategy('access_based', {
    'high_frequency_threshold': 200,
    'burst_optimization': True
})
```

2. 创建多策略组合：
```python
from storage_router.strategies import create_multi_strategy_router

# 使用默认配置创建多策略路由器
strategies = create_multi_strategy_router()

# 使用自定义配置
custom_configs = {
    'time_based': {'hot_data_threshold_hours': 0.5},
    'access_based': {'high_frequency_threshold': 500}
}

custom_weights = {
    'access_based': 0.5,  # Redis专家建议：访问模式权重最高
    'time_based': 0.3,
    'size_based': 0.2
}

strategies = create_multi_strategy_router(custom_configs, custom_weights)
```

3. 配置验证：
```python
from storage_router.strategies import validate_strategy_config

config = {'enable_real_time_optimization': True}
is_valid = validate_strategy_config('time_based', config)
```

策略选择建议（基于Claude-01 Redis专家经验）：
- 高频实时数据：优先使用access_based策略，权重0.5+
- 时序数据分析：time_based和access_based组合，各0.4权重
- 大文件存储：size_based为主(0.6)，time_based为辅(0.4)
- 通用场景：三策略均衡组合，推荐默认权重配置
"""
