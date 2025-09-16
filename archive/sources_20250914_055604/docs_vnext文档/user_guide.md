> 本文已合并至 vNext：../../docs_vnext/70_报告存档/文档管理报告/Misc/user_guide.md

# 用户使用指南

**lianghuakaifa_v2 量化交易系统完整使用教程**

适用人群: 量化交易初学者 → 专业交易员  
难度等级: ⭐⭐⭐  
预计学习时间: 2-4小时

## 📚 目录

1. [快速入门](#快速入门)
2. [系统概览](#系统概览)  
3. [数据获取与管理](#数据获取与管理)
4. [策略开发指南](#策略开发指南)
5. [交易执行](#交易执行)
6. [风险管理](#风险管理)
7. [系统监控](#系统监控)
8. [常见问题解答](#常见问题解答)

## 🚀 快速入门

### 第一次使用系统

#### 1. 环境准备

```bash
# 检查Python版本 (需要3.9+)
python --version

# 克隆项目
git clone https://github.com/lianghua/lianghuakaifa-v2.git
cd lianghuakaifa_v2

# 自动配置环境 (推荐)
python scripts/setup/setup_dev_environment.py
```

#### 2. 启动系统

```bash
# 激活虚拟环境
# Windows:
.venv\Scripts\activate

# Linux/Mac:
source .venv/bin/activate

# 启动系统
python main.py
```

访问 http://localhost:8000 查看系统状态。

#### 3. 验证安装

```bash
# 检查系统健康状态
curl http://localhost:8000/health

# 运行测试套件
pytest tests/ -v

# 查看API文档
# 打开浏览器访问: http://localhost:8000/docs
```

### 5分钟体验教程

#### 获取实时行情数据

```python
import requests

# 获取平安银行实时行情
response = requests.get(
    "http://localhost:8000/api/v1/market_data/realtime/000001.SZ",
    headers={"Authorization": "Bearer <your_token>"}
)

data = response.json()
print(f"平安银行当前价格: {data['current_price']}")
```

#### 创建简单策略

```python
import requests

strategy_config = {
    "name": "我的第一个策略",
    "type": "czsc",
    "config": {
        "symbols": ["000001.SZ"],
        "timeframe": "1d",
        "parameters": {
            "max_position_size": 0.1,
            "stop_loss": 0.05
        }
    }
}

response = requests.post(
    "http://localhost:8000/api/v1/strategies",
    json=strategy_config,
    headers={"Authorization": "Bearer <your_token>"}
)

print(f"策略创建成功，ID: {response.json()['strategy_id']}")
```

## 📊 系统概览

### 五层架构理解

```
用户界面层 (UI)     ← 您主要交互的层面
    ↓
API网关层 (Gateway)  ← 统一入口，认证和限流  
    ↓
业务服务层 (Service) ← 核心业务逻辑处理
    ↓
适配器层 (Adapter)   ← 第三方库集成
    ↓
存储层 (Storage)     ← 四层存储架构
```

### 主要功能模块

| 模块 | 功能描述 | 使用场景 |
|------|----------|----------|
| **市场数据** | 实时/历史数据获取 | 策略研究、实时监控 |
| **策略引擎** | 策略开发与回测 | 量化策略开发 |
| **交易执行** | 订单管理与执行 | 实盘交易 |
| **风险管理** | 风险监控与控制 | 资产保护 |
| **组合管理** | 投资组合优化 | 资产配置 |

## 📈 数据获取与管理

### 支持的数据源

| 数据源 | 数据类型 | 更新频率 | 使用方法 |
|--------|----------|----------|----------|
| **AKShare** | 基础市场数据 | 实时 | 系统自动调用 |
| **Tushare** | 专业金融数据 | 分钟级 | 需要Token配置 |
| **QMT** | 实时交易数据 | 毫秒级 | 需要券商授权 |

### 数据获取实例

#### 获取股票基本信息

```python
# 获取股票列表
import requests

response = requests.get(
    "http://localhost:8000/api/v1/market_data/stocks",
    params={
        "market": "sz",  # 深圳市场
        "status": "L"    # 上市状态
    },
    headers={"Authorization": "Bearer <token>"}
)

stocks = response.json()
print(f"获取到 {len(stocks['data'])} 只股票")
```

#### 获取历史K线数据

```python
# 获取近30天日线数据
response = requests.get(
    "http://localhost:8000/api/v1/market_data/history/000001.SZ",
    params={
        "start_date": "2025-08-01",
        "end_date": "2025-08-29", 
        "frequency": "1d"
    },
    headers={"Authorization": "Bearer <token>"}
)

kline_data = response.json()
print(f"获取到 {len(kline_data['data'])} 个数据点")

# 数据格式
for point in kline_data['data'][:5]:
    print(f"{point['datetime']}: 开{point['open']} 高{point['high']} 低{point['low']} 收{point['close']}")
```

#### 获取技术指标

```python
# 获取移动平均线和RSI指标
response = requests.get(
    "http://localhost:8000/api/v1/market_data/indicators/000001.SZ",
    params={
        "indicators": "ma,rsi,macd",
        "period": 20
    },
    headers={"Authorization": "Bearer <token>"}
)

indicators = response.json()['indicators']
print(f"MA20: {indicators['ma'][-1]}")
print(f"RSI: {indicators['rsi'][-1]}")
```

### 数据存储说明

系统采用四层存储架构：

- **热存储 (Redis)**: 实时数据，毫秒级访问
- **温存储 (ClickHouse)**: 历史数据，适合分析查询
- **冷存储 (MySQL)**: 配置数据，事务性数据
- **冰存储 (MinIO)**: 大文件，长期归档

## 🎯 策略开发指南

### 策略开发流程

```mermaid
graph LR
    A[需求分析] → B[策略设计]
    B → C[编码实现]
    C → D[回测验证]
    D → E[参数优化]
    E → F[模拟交易]
    F → G[实盘部署]
```

### 支持的策略类型

#### 1. CZSC策略 (缠中说禅)

```python
# 创建CZSC策略
czsc_strategy = {
    "name": "CZSC趋势策略",
    "type": "czsc", 
    "config": {
        "symbols": ["000001.SZ", "000002.SZ"],
        "timeframe": "1d",
        "parameters": {
            "min_trend_strength": 0.7,  # 最小趋势强度
            "max_position_size": 0.15,  # 最大仓位
            "stop_loss": 0.05,          # 止损比例
            "take_profit": 0.12         # 止盈比例
        }
    }
}
```

#### 2. VeighNa策略

```python
# 创建VeighNa CTA策略
vnpy_strategy = {
    "name": "双均线策略",
    "type": "vnpy_cta",
    "config": {
        "class_name": "DoubleMaStrategy",
        "parameters": {
            "fast_window": 10,
            "slow_window": 20,
            "fixed_size": 1
        }
    }
}
```

#### 3. 自定义策略

```python
# 自定义策略模板
custom_strategy = {
    "name": "自定义策略",
    "type": "custom",
    "config": {
        "entry_conditions": [
            {"indicator": "rsi", "operator": "<", "value": 30},
            {"indicator": "ma20", "operator": ">", "reference": "close"}
        ],
        "exit_conditions": [
            {"indicator": "rsi", "operator": ">", "value": 70},
            {"profit_target": 0.1},
            {"stop_loss": 0.05}
        ]
    }
}
```

### 策略回测

#### 基本回测

```python
import requests

# 提交回测任务
backtest_config = {
    "strategy_id": "strategy_001",
    "start_date": "2024-01-01", 
    "end_date": "2025-08-29",
    "initial_capital": 1000000,
    "benchmark": "000300.SH"  # 沪深300作为基准
}

response = requests.post(
    "http://localhost:8000/api/v1/backtest/run",
    json=backtest_config,
    headers={"Authorization": "Bearer <token>"}
)

backtest_id = response.json()['backtest_id']
print(f"回测任务提交成功，ID: {backtest_id}")
```

#### 回测结果分析

```python
# 获取回测结果
response = requests.get(
    f"http://localhost:8000/api/v1/backtest/results/{backtest_id}",
    headers={"Authorization": "Bearer <token>"}
)

results = response.json()

# 主要指标
performance = results['performance']
print(f"总收益率: {performance['total_return']:.2%}")
print(f"年化收益率: {performance['annualized_return']:.2%}")
print(f"最大回撤: {performance['max_drawdown']:.2%}")
print(f"夏普比率: {performance['sharpe_ratio']:.2f}")
print(f"胜率: {performance['win_rate']:.2%}")

# 交易统计
print(f"总交易次数: {performance['total_trades']}")
print(f"盈利交易: {performance['winning_trades']}")
print(f"亏损交易: {performance['losing_trades']}")
```

### 策略优化

#### 参数优化

```python
# 网格搜索参数优化
optimization_config = {
    "strategy_id": "strategy_001",
    "optimization_method": "grid_search",
    "parameters": {
        "fast_window": [5, 10, 15, 20],
        "slow_window": [20, 30, 40, 50],
        "stop_loss": [0.03, 0.05, 0.07, 0.10]
    },
    "objective": "sharpe_ratio",  # 优化目标
    "cross_validation": {
        "method": "walk_forward",
        "train_period": 252,  # 训练期：1年
        "test_period": 63     # 测试期：3个月
    }
}

response = requests.post(
    "http://localhost:8000/api/v1/optimization/run",
    json=optimization_config,
    headers={"Authorization": "Bearer <token>"}
)
```

## 💰 交易执行

### 交易前准备

#### 1. 账户配置

```python
# 配置交易账户
account_config = {
    "account_id": "your_account_id",
    "broker": "qmt",  # 支持的券商
    "api_key": "your_api_key",
    "secret_key": "your_secret_key",
    "trading_permissions": ["stock", "etf"]
}

response = requests.post(
    "http://localhost:8000/api/v1/accounts/config",
    json=account_config,
    headers={"Authorization": "Bearer <token>"}
)
```

#### 2. 风险参数设置

```python
# 设置交易风险参数
risk_params = {
    "daily_loss_limit": 0.05,      # 日亏损限制5%
    "single_position_limit": 0.1,   # 单仓位限制10%
    "total_position_limit": 0.8,    # 总仓位限制80%
    "min_order_amount": 10000,      # 最小订单金额
    "max_order_amount": 1000000     # 最大订单金额
}

response = requests.post(
    "http://localhost:8000/api/v1/risk/config",
    json=risk_params,
    headers={"Authorization": "Bearer <token>"}
)
```

### 交易操作

#### 手动下单

```python
# 限价买入
buy_order = {
    "symbol": "000001.SZ",
    "side": "buy",
    "order_type": "limit",
    "quantity": 1000,      # 1000股
    "price": 12.50,        # 限价12.50元
    "time_in_force": "GTC" # 当日有效
}

response = requests.post(
    "http://localhost:8000/api/v1/trading/orders",
    json=buy_order,
    headers={"Authorization": "Bearer <token>"}
)

order_id = response.json()['order_id']
print(f"下单成功，订单号: {order_id}")
```

#### 市价卖出

```python
# 市价卖出
sell_order = {
    "symbol": "000001.SZ", 
    "side": "sell",
    "order_type": "market",
    "quantity": 500        # 卖出500股
}

response = requests.post(
    "http://localhost:8000/api/v1/trading/orders",
    json=sell_order,
    headers={"Authorization": "Bearer <token>"}
)
```

#### 批量操作

```python
# 批量下单
batch_orders = {
    "orders": [
        {
            "symbol": "000001.SZ",
            "side": "buy", 
            "order_type": "limit",
            "quantity": 1000,
            "price": 12.50
        },
        {
            "symbol": "000002.SZ",
            "side": "buy",
            "order_type": "limit", 
            "quantity": 800,
            "price": 25.30
        }
    ]
}

response = requests.post(
    "http://localhost:8000/api/v1/trading/batch_orders",
    json=batch_orders,
    headers={"Authorization": "Bearer <token>"}
)
```

### 订单管理

#### 查询订单状态

```python
# 查询单个订单
response = requests.get(
    f"http://localhost:8000/api/v1/trading/orders/{order_id}",
    headers={"Authorization": "Bearer <token>"}
)

order = response.json()
print(f"订单状态: {order['status']}")
print(f"成交数量: {order['filled_quantity']}")
print(f"成交金额: {order['filled_amount']}")
```

#### 查询历史交易

```python
# 查询今日成交
response = requests.get(
    "http://localhost:8000/api/v1/trading/trades",
    params={
        "date": "2025-08-29",
        "symbol": "000001.SZ"
    },
    headers={"Authorization": "Bearer <token>"}
)

trades = response.json()['trades']
for trade in trades:
    print(f"{trade['timestamp']}: {trade['side']} {trade['quantity']}股 @{trade['price']}")
```

### 自动化交易

#### 策略交易启动

```python
# 启动策略自动交易
auto_trading_config = {
    "strategy_id": "strategy_001",
    "account_id": "account_001",
    "auto_trading": True,
    "max_daily_trades": 50,     # 每日最大交易次数
    "trade_size_method": "fixed", # 固定手数
    "base_trade_size": 1000     # 基础交易数量
}

response = requests.post(
    "http://localhost:8000/api/v1/strategies/strategy_001/auto_trading",
    json=auto_trading_config,
    headers={"Authorization": "Bearer <token>"}
)

print("自动化交易已启动")
```

## ⚠️ 风险管理

### 实时风险监控

#### 仓位风险监控

```python
# 获取实时风险指标
response = requests.get(
    "http://localhost:8000/api/v1/risk/metrics",
    headers={"Authorization": "Bearer <token>"}
)

risk_metrics = response.json()['risk_metrics']

print(f"组合VaR (95%): {risk_metrics['var_95']:.2%}")
print(f"最大回撤: {risk_metrics['maximum_drawdown']:.2%}")
print(f"Beta值: {risk_metrics['beta']:.2f}")

# 检查是否有风险告警
if risk_metrics['var_95'] > 0.05:  # VaR超过5%
    print("⚠️  风险告警: VaR过高，请注意控制仓位")
```

#### 设置风险告警

```python
# 配置风险告警规则
alert_rules = {
    "rules": [
        {
            "name": "VaR告警",
            "metric": "var_95",
            "operator": ">",
            "threshold": 0.05,
            "action": "email_notify"
        },
        {
            "name": "回撤告警", 
            "metric": "current_drawdown",
            "operator": ">",
            "threshold": 0.08,
            "action": "stop_trading"
        },
        {
            "name": "单股仓位告警",
            "metric": "position_weight",
            "operator": ">", 
            "threshold": 0.15,
            "action": "reduce_position"
        }
    ]
}

response = requests.post(
    "http://localhost:8000/api/v1/risk/alert_rules",
    json=alert_rules,
    headers={"Authorization": "Bearer <token>"}
)
```

### 风险控制措施

#### 止损止盈设置

```python
# 为持仓设置止损止盈
stop_loss_config = {
    "symbol": "000001.SZ",
    "stop_loss_percent": 0.05,    # 5%止损
    "take_profit_percent": 0.12,  # 12%止盈
    "trailing_stop": True,        # 移动止损
    "trailing_percent": 0.03      # 移动止损幅度3%
}

response = requests.post(
    "http://localhost:8000/api/v1/risk/stop_orders",
    json=stop_loss_config,
    headers={"Authorization": "Bearer <token>"}
)
```

#### 紧急停止交易

```python
# 紧急停止所有策略交易
response = requests.post(
    "http://localhost:8000/api/v1/trading/emergency_stop",
    headers={"Authorization": "Bearer <token>"}
)

print("紧急停止交易已执行")
```

## 📊 系统监控

### 实时监控面板

#### 系统状态监控

```python
# 获取系统整体状态
response = requests.get(
    "http://localhost:8000/api/v1/system/status",
    headers={"Authorization": "Bearer <token>"}
)

status = response.json()

print("=== 系统状态 ===")
print(f"系统运行时间: {status['uptime']}秒")
print(f"CPU使用率: {status['cpu_usage']:.1%}")
print(f"内存使用率: {status['memory_usage']:.1%}")

print("\n=== 服务状态 ===")
for service, info in status['services'].items():
    status_icon = "✅" if info['status'] == 'healthy' else "❌"
    print(f"{status_icon} {service}: {info['status']}")
```

#### 交易监控

```python
# 获取今日交易统计
response = requests.get(
    "http://localhost:8000/api/v1/monitoring/trading_stats",
    params={"date": "2025-08-29"},
    headers={"Authorization": "Bearer <token>"}
)

stats = response.json()

print("=== 今日交易统计 ===")
print(f"总交易次数: {stats['total_trades']}")
print(f"总成交额: ¥{stats['total_turnover']:,.2f}")
print(f"盈利交易: {stats['profitable_trades']} ({stats['win_rate']:.1%})")
print(f"当日收益: {stats['daily_return']:+.2%}")
```

### 性能分析

#### API性能监控

```python
# 获取API性能指标
response = requests.get(
    "http://localhost:8000/api/v1/monitoring/api_metrics",
    headers={"Authorization": "Bearer <token>"}
)

metrics = response.json()

print("=== API性能指标 ===")
print(f"请求数/秒: {metrics['requests_per_second']:.0f}")
print(f"平均响应时间: {metrics['average_response_time']:.0f}ms")
print(f"错误率: {metrics['error_rate']:.2%}")

# 慢查询分析
if 'slow_queries' in metrics:
    print("\n=== 慢查询 ===")
    for query in metrics['slow_queries']:
        print(f"{query['endpoint']}: {query['response_time']:.0f}ms")
```

## ❓ 常见问题解答

### Q1: 系统启动失败怎么办？

**A:** 按以下步骤排查：

1. **检查Python版本**
   ```bash
   python --version  # 需要3.9+
   ```

2. **检查依赖安装**
   ```bash
   pip install -r requirements.txt
   ```

3. **检查数据库服务**
   ```bash
   python scripts/database/check_databases.py
   ```

4. **查看错误日志**
   ```bash
   tail -f logs/application.log
   ```

### Q2: API调用返回401未授权错误？

**A:** 检查认证配置：

1. **获取访问令牌**
   ```python
   import requests
   
   response = requests.post(
       "http://localhost:8000/api/v1/auth/login",
       json={
           "username": "your_username", 
           "password": "your_password"
       }
   )
   
   token = response.json()['access_token']
   ```

2. **正确使用令牌**
   ```python
   headers = {"Authorization": f"Bearer {token}"}
   ```

### Q3: 策略回测结果不理想？

**A:** 优化建议：

1. **检查数据质量**
   - 验证历史数据完整性
   - 确认数据没有未来偏差

2. **参数调优**
   - 使用参数优化功能
   - 进行交叉验证

3. **策略逻辑审查**
   - 检查入场出场条件
   - 验证风险控制逻辑

### Q4: 实盘交易与回测结果差异大？

**A:** 常见原因及解决方案：

1. **滑点和手续费**
   ```python
   # 在回测中设置真实的交易成本
   backtest_config = {
       "commission_rate": 0.0003,  # 手续费率
       "slippage": 0.001,          # 滑点
       "min_commission": 5         # 最小手续费
   }
   ```

2. **流动性问题**
   - 避免交易小盘股
   - 分批建仓减少冲击

3. **数据时间差**
   - 确保使用实时数据
   - 注意时间同步问题

### Q5: 如何提高系统性能？

**A:** 性能优化建议：

1. **数据库优化**
   ```bash
   # 检查数据库连接池
   python scripts/check_db_connections.py
   
   # 优化数据库索引
   python scripts/optimize_db_indexes.py
   ```

2. **缓存优化**
   - 启用Redis缓存
   - 合理设置缓存TTL

3. **并发控制**
   ```python
   # 调整工作进程数
   uvicorn main:app --workers 4
   ```

### Q6: 数据源API限制怎么处理？

**A:** 限流处理策略：

1. **实现请求限流**
   ```python
   import time
   from functools import wraps
   
   def rate_limit(calls_per_second):
       def decorator(func):
           last_called = [0.0]
           @wraps(func)
           def wrapper(*args, **kwargs):
               elapsed = time.time() - last_called[0]
               left_to_wait = 1.0 / calls_per_second - elapsed
               if left_to_wait > 0:
                   time.sleep(left_to_wait)
               ret = func(*args, **kwargs)
               last_called[0] = time.time()
               return ret
           return wrapper
       return decorator
   ```

2. **使用多个数据源**
   - 配置主备数据源
   - 实现自动切换

3. **本地数据缓存**
   - 缓存历史数据
   - 减少重复请求

### Q7: 如何处理策略亏损？

**A:** 亏损管理策略：

1. **及时止损**
   ```python
   # 设置严格的止损规则
   stop_loss_config = {
       "daily_loss_limit": 0.02,  # 日亏损2%停止
       "strategy_loss_limit": 0.1, # 策略亏损10%停止
       "drawdown_limit": 0.15     # 回撤15%停止
   }
   ```

2. **仓位控制**
   ```python
   # 根据策略表现调整仓位
   if strategy_performance < 0.1:  # 表现不佳
       position_size *= 0.5  # 减半仓位
   ```

3. **策略诊断**
   - 分析亏损原因
   - 检查市场环境变化
   - 考虑暂停策略

## 📞 技术支持

### 获取帮助的方式

1. **文档查阅**: 首先查看相关文档
2. **GitHub Issues**: 提交bug报告或功能建议
3. **微信群**: 加入用户交流群获取实时帮助
4. **邮件支持**: 发送邮件到 support@lianghua.com

### 反馈与建议

我们欢迎您的反馈和建议，这将帮助我们不断改进系统：

- 🐛 **Bug反馈**: 请提供详细的复现步骤
- 💡 **功能建议**: 描述您的使用场景和需求
- 📝 **文档改进**: 指出文档不清楚的地方
- ⭐ **体验评价**: 分享您的使用体验

---

*用户指南版本: v2.0 | 最后更新: 2025-08-29 | 适用系统版本: lianghuakaifa_v2 2.0+*

**祝您量化交易顺利！** 🚀📈💰
