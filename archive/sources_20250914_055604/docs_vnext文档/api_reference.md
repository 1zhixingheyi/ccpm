> 本文已合并至 vNext：../../docs_vnext/03_模块/api_reference.md

# API 接口文档

**lianghuakaifa_v2 RESTful API 完整参考**

版本: v2.0  
更新时间: 2025-08-29  
基础URL: `http://localhost:8000/api/v1`

## 📋 目录

- [认证与授权](#认证与授权)
- [市场数据接口](#市场数据接口)
- [交易管理接口](#交易管理接口)
- [策略管理接口](#策略管理接口)
- [风险管理接口](#风险管理接口)
- [系统管理接口](#系统管理接口)
- [WebSocket接口](#websocket接口)
- [错误处理](#错误处理)

## 🔐 认证与授权

### 获取访问令牌

```http
POST /auth/login
Content-Type: application/json

{
    "username": "your_username",
    "password": "your_password"
}
```

**响应示例:**
```json
{
    "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
    "token_type": "bearer",
    "expires_in": 3600,
    "user_info": {
        "user_id": "12345",
        "username": "trader_001",
        "role": "trader",
        "permissions": ["read_market_data", "place_orders"]
    }
}
```

### 令牌使用

所有API请求都需要在Header中包含访问令牌：

```http
Authorization: Bearer <your_access_token>
```

## 📊 市场数据接口

### 获取实时行情

```http
GET /market_data/realtime/{symbol}
```

**路径参数:**
- `symbol` (string): 股票代码，如 "000001.SZ"

**响应示例:**
```json
{
    "symbol": "000001.SZ",
    "name": "平安银行",
    "current_price": 12.58,
    "change": 0.15,
    "change_percent": 1.21,
    "volume": 45682300,
    "turnover": 574892156.00,
    "high": 12.68,
    "low": 12.43,
    "open": 12.45,
    "prev_close": 12.43,
    "timestamp": "2025-08-29T14:30:00Z",
    "market_status": "trading"
}
```

### 获取历史数据

```http
GET /market_data/history/{symbol}?start_date={start}&end_date={end}&frequency={freq}
```

**路径参数:**
- `symbol` (string): 股票代码

**查询参数:**
- `start_date` (string): 开始日期，格式 "YYYY-MM-DD"
- `end_date` (string): 结束日期，格式 "YYYY-MM-DD"  
- `frequency` (string): 频率，可选值: "1min", "5min", "15min", "30min", "1h", "1d"

**响应示例:**
```json
{
    "symbol": "000001.SZ",
    "frequency": "1d",
    "data": [
        {
            "datetime": "2025-08-29T00:00:00Z",
            "open": 12.45,
            "high": 12.68,
            "low": 12.43,
            "close": 12.58,
            "volume": 45682300,
            "amount": 574892156.00
        }
        // ... more data points
    ],
    "count": 100,
    "has_more": false
}
```

### 获取技术指标

```http
GET /market_data/indicators/{symbol}?indicators={indicators}&period={period}
```

**路径参数:**
- `symbol` (string): 股票代码

**查询参数:**
- `indicators` (string): 指标名称，多个用逗号分隔，如 "ma,rsi,macd"
- `period` (int): 计算周期，默认20

**响应示例:**
```json
{
    "symbol": "000001.SZ",
    "indicators": {
        "ma": [12.45, 12.48, 12.52, 12.58],
        "rsi": [45.2, 48.1, 52.3, 55.7],
        "macd": {
            "dif": [0.12, 0.15, 0.18, 0.21],
            "dea": [0.10, 0.12, 0.14, 0.16],
            "histogram": [0.02, 0.03, 0.04, 0.05]
        }
    },
    "timestamp": "2025-08-29T14:30:00Z"
}
```

## 💰 交易管理接口

### 下单接口

```http
POST /trading/orders
Content-Type: application/json

{
    "symbol": "000001.SZ",
    "side": "buy",
    "order_type": "limit",
    "quantity": 100,
    "price": 12.50,
    "time_in_force": "GTC",
    "strategy_id": "strategy_001"
}
```

**请求参数:**
- `symbol` (string): 股票代码
- `side` (string): 买卖方向，"buy" 或 "sell"
- `order_type` (string): 订单类型，"market", "limit", "stop", "stop_limit"
- `quantity` (int): 数量
- `price` (float): 价格 (限价单必填)
- `time_in_force` (string): 有效期，"GTC", "IOC", "FOK"
- `strategy_id` (string): 关联策略ID

**响应示例:**
```json
{
    "order_id": "20250829001",
    "client_order_id": "client_001",
    "symbol": "000001.SZ",
    "side": "buy",
    "order_type": "limit",
    "quantity": 100,
    "price": 12.50,
    "status": "pending",
    "filled_quantity": 0,
    "filled_amount": 0.0,
    "average_price": 0.0,
    "commission": 0.0,
    "created_at": "2025-08-29T14:30:00Z",
    "updated_at": "2025-08-29T14:30:00Z"
}
```

### 查询订单

```http
GET /trading/orders/{order_id}
```

**路径参数:**
- `order_id` (string): 订单ID

**响应示例:**
```json
{
    "order_id": "20250829001",
    "symbol": "000001.SZ",
    "side": "buy",
    "order_type": "limit",
    "quantity": 100,
    "price": 12.50,
    "status": "filled",
    "filled_quantity": 100,
    "filled_amount": 1250.0,
    "average_price": 12.50,
    "commission": 6.25,
    "created_at": "2025-08-29T14:30:00Z",
    "updated_at": "2025-08-29T14:30:15Z",
    "fills": [
        {
            "fill_id": "fill_001",
            "quantity": 100,
            "price": 12.50,
            "commission": 6.25,
            "timestamp": "2025-08-29T14:30:15Z"
        }
    ]
}
```

### 获取持仓

```http
GET /trading/positions
```

**响应示例:**
```json
{
    "positions": [
        {
            "symbol": "000001.SZ",
            "quantity": 1000,
            "available_quantity": 800,
            "frozen_quantity": 200,
            "average_cost": 12.35,
            "current_price": 12.58,
            "market_value": 12580.0,
            "unrealized_pnl": 230.0,
            "unrealized_pnl_percent": 1.86,
            "updated_at": "2025-08-29T14:30:00Z"
        }
    ],
    "total_market_value": 125800.0,
    "total_cash": 50000.0,
    "total_assets": 175800.0,
    "total_pnl": 2300.0,
    "total_pnl_percent": 1.33
}
```

### 撤销订单

```http
DELETE /trading/orders/{order_id}
```

**响应示例:**
```json
{
    "order_id": "20250829001",
    "status": "cancelled",
    "message": "订单已成功撤销"
}
```

## 🎯 策略管理接口

### 创建策略

```http
POST /strategies
Content-Type: application/json

{
    "name": "CZSC_Strategy_001",
    "type": "czsc",
    "description": "基于缠中说禅的策略",
    "config": {
        "symbols": ["000001.SZ", "000002.SZ"],
        "timeframe": "1d",
        "parameters": {
            "max_position_size": 0.1,
            "stop_loss": 0.05,
            "take_profit": 0.15
        }
    },
    "risk_management": {
        "max_drawdown": 0.1,
        "position_size_limit": 0.2
    }
}
```

**响应示例:**
```json
{
    "strategy_id": "strategy_001",
    "name": "CZSC_Strategy_001",
    "type": "czsc",
    "status": "inactive",
    "config": {...},
    "created_at": "2025-08-29T14:30:00Z",
    "updated_at": "2025-08-29T14:30:00Z"
}
```

### 启动策略

```http
POST /strategies/{strategy_id}/start
```

**响应示例:**
```json
{
    "strategy_id": "strategy_001",
    "status": "running",
    "message": "策略已成功启动",
    "started_at": "2025-08-29T14:30:00Z"
}
```

### 获取策略性能

```http
GET /strategies/{strategy_id}/performance?start_date={start}&end_date={end}
```

**响应示例:**
```json
{
    "strategy_id": "strategy_001",
    "period": {
        "start_date": "2025-08-01",
        "end_date": "2025-08-29"
    },
    "performance": {
        "total_return": 0.158,
        "annualized_return": 0.234,
        "sharpe_ratio": 1.45,
        "max_drawdown": 0.032,
        "volatility": 0.162,
        "win_rate": 0.68,
        "profit_loss_ratio": 1.85,
        "total_trades": 127,
        "winning_trades": 86,
        "losing_trades": 41
    },
    "daily_returns": [
        {"date": "2025-08-01", "return": 0.012},
        {"date": "2025-08-02", "return": -0.005},
        // ... more data
    ],
    "positions_history": [...],
    "trades_history": [...]
}
```

## ⚠️ 风险管理接口

### 获取风险指标

```http
GET /risk/metrics?portfolio_id={portfolio_id}
```

**响应示例:**
```json
{
    "portfolio_id": "portfolio_001",
    "risk_metrics": {
        "var_95": 0.025,
        "var_99": 0.045,
        "cvar_95": 0.035,
        "beta": 1.12,
        "correlation_with_market": 0.78,
        "tracking_error": 0.045,
        "information_ratio": 0.85,
        "maximum_drawdown": 0.032,
        "calmar_ratio": 2.45
    },
    "position_risks": [
        {
            "symbol": "000001.SZ",
            "weight": 0.15,
            "var_contribution": 0.12,
            "risk_score": "medium"
        }
    ],
    "updated_at": "2025-08-29T14:30:00Z"
}
```

### 风险告警

```http
GET /risk/alerts?status={status}
```

**响应示例:**
```json
{
    "alerts": [
        {
            "alert_id": "alert_001",
            "type": "position_limit",
            "level": "warning",
            "symbol": "000001.SZ",
            "message": "持仓比例接近上限",
            "threshold": 0.2,
            "current_value": 0.18,
            "created_at": "2025-08-29T14:25:00Z",
            "status": "active"
        }
    ],
    "count": 1
}
```

## ⚙️ 系统管理接口

### 系统健康检查

```http
GET /system/health
```

**响应示例:**
```json
{
    "status": "healthy",
    "components": {
        "database": {
            "mysql": {"status": "healthy", "response_time": 5},
            "redis": {"status": "healthy", "response_time": 2},
            "clickhouse": {"status": "healthy", "response_time": 12},
            "minio": {"status": "healthy", "response_time": 8}
        },
        "services": {
            "market_data": {"status": "healthy", "uptime": 86400},
            "trading": {"status": "healthy", "uptime": 86400},
            "risk_management": {"status": "healthy", "uptime": 86400}
        }
    },
    "version": "2.0.0",
    "uptime": 86400,
    "timestamp": "2025-08-29T14:30:00Z"
}
```

### 系统指标

```http
GET /system/metrics
```

**响应示例:**
```json
{
    "performance": {
        "cpu_usage": 0.25,
        "memory_usage": 0.68,
        "disk_usage": 0.45,
        "network_io": {
            "bytes_sent": 1048576000,
            "bytes_received": 2097152000
        }
    },
    "api_metrics": {
        "requests_per_second": 1250,
        "average_response_time": 0.025,
        "error_rate": 0.001
    },
    "database_metrics": {
        "connections_active": 25,
        "queries_per_second": 850,
        "cache_hit_rate": 0.95
    }
}
```

## 🔗 WebSocket接口

### 实时数据订阅

**连接URL:** `ws://localhost:8000/ws/market_data`

**订阅消息:**
```json
{
    "action": "subscribe",
    "symbols": ["000001.SZ", "000002.SZ"],
    "data_types": ["tick", "kline_1min", "order_book"]
}
```

**数据推送示例:**
```json
{
    "type": "tick",
    "symbol": "000001.SZ",
    "data": {
        "price": 12.58,
        "volume": 1000,
        "timestamp": "2025-08-29T14:30:00Z"
    }
}
```

### 交易状态推送

**连接URL:** `ws://localhost:8000/ws/trading`

**订单状态推送:**
```json
{
    "type": "order_update",
    "order_id": "20250829001",
    "status": "filled",
    "filled_quantity": 100,
    "timestamp": "2025-08-29T14:30:15Z"
}
```

## ❌ 错误处理

### 标准错误格式

```json
{
    "error": {
        "code": "INVALID_PARAMETER",
        "message": "参数验证失败",
        "details": "symbol参数格式不正确",
        "timestamp": "2025-08-29T14:30:00Z",
        "request_id": "req_123456789"
    }
}
```

### 常见错误代码

| 错误码 | HTTP状态码 | 描述 |
|--------|------------|------|
| `INVALID_PARAMETER` | 400 | 参数验证失败 |
| `UNAUTHORIZED` | 401 | 未授权访问 |
| `FORBIDDEN` | 403 | 权限不足 |
| `NOT_FOUND` | 404 | 资源不存在 |
| `RATE_LIMIT_EXCEEDED` | 429 | 请求频率超限 |
| `INTERNAL_ERROR` | 500 | 服务内部错误 |
| `SERVICE_UNAVAILABLE` | 503 | 服务不可用 |

### 限流规则

- **认证接口**: 10次/分钟
- **市场数据**: 100次/分钟
- **交易接口**: 50次/分钟
- **其他接口**: 200次/分钟

## 📝 API版本

当前API版本为 `v1`，未来版本更新会保持向后兼容。新版本会通过URL路径区分：

- `v1`: `/api/v1/`
- `v2`: `/api/v2/` (未来版本)

## 📞 技术支持

- **文档更新**: 本文档会随API更新同步维护
- **问题反馈**: 请通过GitHub Issues报告API问题
- **技术交流**: 加入开发者微信群获取技术支持

---

*API文档版本: v2.0 | 最后更新: 2025-08-29 | 维护者: lianghuakaifa_v2开发团队*
