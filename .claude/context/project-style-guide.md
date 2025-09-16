# 项目代码规范与风格指南

---
created: 2025-09-16T05:10:53Z
last_updated: 2025-09-16T05:10:53Z
version: 1.0
author: Claude Code PM System
---

## 代码风格约定

### Python 编码规范

#### 基础规范遵循
```python
# 遵循 PEP 8 标准
# 使用 Black 自动格式化
# 使用 isort 管理导入
# 使用 mypy 进行类型检查

# 示例：函数定义
def calculate_sharpe_ratio(
    returns: pd.Series,
    risk_free_rate: float = 0.02
) -> float:
    """计算夏普比率

    Args:
        returns: 收益率序列
        risk_free_rate: 无风险利率，默认2%

    Returns:
        夏普比率值

    Raises:
        ValueError: 当收益率序列为空时
    """
    if returns.empty:
        raise ValueError("收益率序列不能为空")

    excess_returns = returns - risk_free_rate / 252
    return excess_returns.mean() / excess_returns.std() * np.sqrt(252)
```

#### 命名约定
```python
# 变量和函数: snake_case
portfolio_return = calculate_portfolio_return()
trading_signal = generate_trading_signal()

# 类名: PascalCase
class TradingStrategy:
    class PortfolioManager:
    class RiskController:

# 常量: UPPER_SNAKE_CASE
DEFAULT_POSITION_SIZE = 0.1
MAX_DRAWDOWN_THRESHOLD = 0.2
TRADING_COMMISSION_RATE = 0.001

# 私有变量和方法: 前缀下划线
class Strategy:
    def __init__(self):
        self._position = 0
        self._last_signal = None

    def _calculate_position_size(self) -> float:
        return self._position * self.leverage
```

### 文件和目录命名

#### 目录结构命名
```
量化交易系统目录命名规范:

数据相关:
  data_sources/           # 数据源
  data_processing/        # 数据处理
  market_data/           # 市场数据

策略相关:
  trading_strategies/     # 交易策略
  strategy_research/      # 策略研究
  backtest_engine/       # 回测引擎

系统架构:
  core_engine/           # 核心引擎
  execution_engine/      # 执行引擎
  risk_management/       # 风险管理

工具和配置:
  utils/                # 工具函数
  configs/              # 配置文件
  scripts/              # 脚本文件
```

#### 文件命名模式
```python
# Python 模块文件
portfolio_optimizer.py      # 组合优化器
risk_calculator.py          # 风险计算器
data_preprocessor.py        # 数据预处理器

# 配置文件
trading_config.yaml         # 交易配置
database_config.json        # 数据库配置
logging_config.ini          # 日志配置

# 脚本文件
daily_report_generator.py   # 日报生成器
strategy_backtester.py      # 策略回测器
data_downloader.py          # 数据下载器

# 测试文件
test_portfolio_optimizer.py  # 测试组合优化器
test_risk_calculator.py     # 测试风险计算器
```

### 代码组织原则

#### 导入管理
```python
# 标准库导入
import os
import sys
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Union

# 第三方库导入
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.preprocessing import StandardScaler

# 项目内部导入
from core_engine.trading_engine import TradingEngine
from data_processing.market_data import MarketDataProvider
from utils.logging_config import setup_logger
```

#### 类和函数组织
```python
class TradingStrategy:
    """交易策略基类

    提供交易策略的基础框架和通用方法。
    所有具体策略都应该继承此类。
    """

    # 类变量
    STRATEGY_TYPE = "base"
    MIN_TRADING_AMOUNT = 1000

    def __init__(self, name: str, config: Dict):
        """初始化策略

        Args:
            name: 策略名称
            config: 策略配置参数
        """
        self.name = name
        self.config = config
        self._logger = setup_logger(f"strategy.{name}")

    # 公共方法
    def initialize(self) -> None:
        """策略初始化"""
        pass

    def generate_signals(self, market_data: pd.DataFrame) -> pd.Series:
        """生成交易信号

        Args:
            market_data: 市场数据

        Returns:
            交易信号序列
        """
        raise NotImplementedError("子类必须实现此方法")

    # 私有方法
    def _validate_data(self, data: pd.DataFrame) -> bool:
        """验证数据有效性"""
        return not data.empty and data.index.is_monotonic_increasing

    def _log_performance(self, metrics: Dict) -> None:
        """记录策略表现"""
        self._logger.info(f"策略 {self.name} 表现指标: {metrics}")
```

### 注释和文档规范

#### 函数文档字符串
```python
def calculate_var(
    returns: pd.Series,
    confidence_level: float = 0.05,
    method: str = "historical"
) -> float:
    """计算在险价值(Value at Risk)

    使用指定方法计算给定置信水平下的VaR值。

    Args:
        returns: 收益率序列，应为日收益率
        confidence_level: 置信水平，默认5%（95%置信度）
        method: 计算方法，可选 'historical'、'parametric'、'monte_carlo'

    Returns:
        VaR值，负数表示损失

    Raises:
        ValueError: 当收益率序列为空或置信水平不在(0,1)范围内
        NotImplementedError: 当指定的方法未实现时

    Examples:
        >>> returns = pd.Series([0.01, -0.02, 0.015, -0.01, 0.005])
        >>> var_5 = calculate_var(returns, confidence_level=0.05)
        >>> print(f"5% VaR: {var_5:.4f}")
        5% VaR: -0.0200

    Note:
        历史方法使用经验分位数，参数方法假设正态分布，
        蒙特卡洛方法使用随机模拟。
    """
    if returns.empty:
        raise ValueError("收益率序列不能为空")

    if not 0 < confidence_level < 1:
        raise ValueError("置信水平必须在(0,1)范围内")

    if method == "historical":
        return returns.quantile(confidence_level)
    elif method == "parametric":
        mu, sigma = returns.mean(), returns.std()
        return mu + sigma * norm.ppf(confidence_level)
    elif method == "monte_carlo":
        raise NotImplementedError("蒙特卡洛方法尚未实现")
    else:
        raise ValueError(f"未知的计算方法: {method}")
```

#### 代码内注释规范
```python
def rebalance_portfolio(
    current_positions: Dict[str, float],
    target_weights: Dict[str, float],
    market_prices: Dict[str, float]
) -> Dict[str, float]:
    """组合再平衡"""

    # 计算当前组合总价值
    total_value = sum(
        pos * market_prices[symbol]
        for symbol, pos in current_positions.items()
    )

    # 计算目标仓位
    target_positions = {}
    for symbol, weight in target_weights.items():
        # 目标金额 = 总价值 * 目标权重
        target_amount = total_value * weight
        # 目标仓位 = 目标金额 / 当前价格
        target_positions[symbol] = target_amount / market_prices[symbol]

    # 计算需要调整的仓位差异
    position_changes = {}
    for symbol in target_positions:
        current_pos = current_positions.get(symbol, 0)
        target_pos = target_positions[symbol]
        # 正数表示买入，负数表示卖出
        position_changes[symbol] = target_pos - current_pos

    return position_changes
```

### 配置文件规范

#### YAML 配置格式
```yaml
# trading_config.yaml
# 交易系统配置文件

# 基础配置
system:
  name: "量化交易系统v2"
  version: "2.0.0"
  environment: "production"  # development, testing, production

# 数据源配置
data_sources:
  market_data:
    provider: "wind"
    api_key: "${WIND_API_KEY}"
    timeout: 30
    retry_count: 3

  fundamental_data:
    provider: "bloomberg"
    subscription_level: "professional"

# 交易配置
trading:
  # 交易时间
  trading_hours:
    start: "09:30:00"
    end: "15:00:00"
    timezone: "Asia/Shanghai"

  # 风险控制
  risk_limits:
    max_position_size: 0.1        # 最大单一仓位10%
    max_daily_loss: 0.02          # 最大日损失2%
    max_drawdown: 0.15            # 最大回撤15%

  # 交易成本
  transaction_costs:
    commission_rate: 0.001        # 佣金费率0.1%
    slippage_bps: 5              # 滑点5个基点

# 策略配置
strategies:
  momentum_strategy:
    enabled: true
    lookback_period: 20
    rebalance_frequency: "daily"
    weight: 0.3

  mean_reversion_strategy:
    enabled: true
    lookback_period: 5
    zscore_threshold: 2.0
    weight: 0.4

# 日志配置
logging:
  level: "INFO"
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
  file_path: "logs/trading_system.log"
  max_file_size: "10MB"
  backup_count: 5
```

#### JSON 配置格式
```json
{
  "database": {
    "host": "localhost",
    "port": 5432,
    "name": "quantitative_trading",
    "user": "trader",
    "password": "${DB_PASSWORD}",
    "pool_size": 10,
    "max_overflow": 20,
    "pool_timeout": 30
  },
  "redis": {
    "host": "localhost",
    "port": 6379,
    "db": 0,
    "password": "${REDIS_PASSWORD}",
    "connection_pool_size": 50
  },
  "mcp_servers": {
    "max_concurrent": 6,
    "memory_limit_mb": 1000,
    "auto_cleanup": true,
    "restart_on_failure": true,
    "health_check_interval": 300
  }
}
```

### 测试代码规范

#### 单元测试结构
```python
# test_portfolio_optimizer.py
import unittest
import pandas as pd
import numpy as np
from unittest.mock import Mock, patch

from core_engine.portfolio_optimizer import PortfolioOptimizer


class TestPortfolioOptimizer(unittest.TestCase):
    """组合优化器测试类"""

    def setUp(self):
        """测试前准备"""
        self.optimizer = PortfolioOptimizer()

        # 创建测试数据
        dates = pd.date_range('2023-01-01', periods=100)
        self.test_returns = pd.DataFrame({
            'AAPL': np.random.normal(0.001, 0.02, 100),
            'MSFT': np.random.normal(0.0005, 0.015, 100),
            'GOOGL': np.random.normal(0.0008, 0.018, 100)
        }, index=dates)

    def test_calculate_optimal_weights_valid_input(self):
        """测试有效输入的最优权重计算"""
        weights = self.optimizer.calculate_optimal_weights(
            self.test_returns,
            method='mean_variance'
        )

        # 验证权重总和为1
        self.assertAlmostEqual(weights.sum(), 1.0, places=6)

        # 验证权重非负
        self.assertTrue(all(weights >= 0))

        # 验证权重数量正确
        self.assertEqual(len(weights), 3)

    def test_calculate_optimal_weights_empty_data(self):
        """测试空数据的异常处理"""
        empty_data = pd.DataFrame()

        with self.assertRaises(ValueError) as context:
            self.optimizer.calculate_optimal_weights(empty_data)

        self.assertIn("数据不能为空", str(context.exception))

    def test_calculate_optimal_weights_insufficient_data(self):
        """测试数据不足的异常处理"""
        insufficient_data = self.test_returns.head(5)  # 只有5天数据

        with self.assertRaises(ValueError) as context:
            self.optimizer.calculate_optimal_weights(insufficient_data)

        self.assertIn("数据量不足", str(context.exception))

    @patch('core_engine.portfolio_optimizer.minimize')
    def test_optimization_failure_handling(self, mock_minimize):
        """测试优化失败的处理"""
        # 模拟优化失败
        mock_result = Mock()
        mock_result.success = False
        mock_result.message = "优化失败"
        mock_minimize.return_value = mock_result

        with self.assertRaises(RuntimeError) as context:
            self.optimizer.calculate_optimal_weights(self.test_returns)

        self.assertIn("优化失败", str(context.exception))

    def tearDown(self):
        """测试后清理"""
        pass


if __name__ == '__main__':
    unittest.main()
```

### 错误处理规范

#### 异常定义和使用
```python
# exceptions.py - 自定义异常类
class TradingSystemError(Exception):
    """交易系统基础异常"""
    pass

class DataError(TradingSystemError):
    """数据相关异常"""
    pass

class StrategyError(TradingSystemError):
    """策略相关异常"""
    pass

class RiskLimitError(TradingSystemError):
    """风险限制异常"""
    pass

# 使用示例
def execute_trade(symbol: str, quantity: int, price: float):
    """执行交易"""
    try:
        # 风险检查
        if not _check_risk_limits(symbol, quantity, price):
            raise RiskLimitError(
                f"交易 {symbol} {quantity}股 超出风险限制"
            )

        # 执行交易
        order_id = _submit_order(symbol, quantity, price)
        logger.info(f"交易提交成功，订单号: {order_id}")
        return order_id

    except RiskLimitError:
        logger.warning(f"风险控制阻止交易: {symbol}")
        raise
    except Exception as e:
        logger.error(f"交易执行失败: {e}")
        raise TradingSystemError(f"交易执行失败: {e}") from e
```

### 性能优化规范

#### 代码性能考虑
```python
# 使用向量化操作而非循环
# 优化前
def calculate_returns_slow(prices: pd.DataFrame) -> pd.DataFrame:
    returns = pd.DataFrame(index=prices.index[1:], columns=prices.columns)
    for i in range(1, len(prices)):
        for col in prices.columns:
            returns.iloc[i-1][col] = (prices.iloc[i][col] / prices.iloc[i-1][col]) - 1
    return returns

# 优化后
def calculate_returns_fast(prices: pd.DataFrame) -> pd.DataFrame:
    return prices.pct_change().dropna()

# 使用缓存减少重复计算
from functools import lru_cache

@lru_cache(maxsize=128)
def get_trading_calendar(year: int) -> pd.DatetimeIndex:
    """获取交易日历（带缓存）"""
    # 昂贵的计算...
    pass

# 使用适当的数据类型
def optimize_dataframe_memory(df: pd.DataFrame) -> pd.DataFrame:
    """优化DataFrame内存使用"""
    for col in df.columns:
        if df[col].dtype == 'float64':
            df[col] = pd.to_numeric(df[col], downcast='float')
        elif df[col].dtype == 'int64':
            df[col] = pd.to_numeric(df[col], downcast='integer')
    return df
```