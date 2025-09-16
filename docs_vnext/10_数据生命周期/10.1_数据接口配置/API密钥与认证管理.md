# API 密钥与认证管理

> 安全优先：密钥不入库、不入日志、最小权限

## 存储与加载

- 使用环境变量（.env/.env.local）加载，示例见配置模板
- CI/CD 通过 Secret/Protected Var 注入
- 本地开发使用 .env.local，禁止提交仓库

## 轮换与权限

- 建议季度轮换（或供应商要求频率）
- 为不同环境（dev/stg/prod）配置独立密钥与权限域
- 最小权限：只开放所需的具体接口范围

## 日志与脱敏

- 禁止输出明文：仅打印 token 前后 4 位
- 错误日志脱敏：AUTH_FAILED 不包含原始凭据
- 敏感配置统一走配置管理器读取

## 常见数据源字段

- Tushare: TUSHARE_TOKEN
- Alpha Vantage: ALPHA_VANTAGE_API_KEY
- IEX Cloud: IEX_CLOUD_TOKEN
- OANDA: OANDA_API_KEY / OANDA_ACCOUNT
- Binance: BINANCE_API_KEY / BINANCE_SECRET_KEY
- CurrencyLayer: CURRENCYLAYER_API_KEY
- OpenExchangeRates: OPENEXRATES_API_KEY
- CryptoCompare: CRYPTOCOMPARE_API_KEY

## 鉴权方式

- HTTP Header: Authorization: Bearer <token>
- Query 参数: ?token=<>
- 自定义 TCP/WS：连接握手阶段携带

