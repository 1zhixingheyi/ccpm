# WARM 层（ClickHouse）

- 分区：分钟按日，日线按月，财务按年
- 表引擎：MergeTree 家族；TTL与合并策略
- 索引：稀疏索引与主键组合
- 压缩：列式压缩与编码

## 表前缀规范与示例（采纳：表名前缀标准化完成报告）

- 规范：ClickHouse 表使用前缀 `clickhouse_`，与存储类型强绑定。
- 示例映射：
  - `stock_holder_trade` → `clickhouse_stock_holder_trade`
  - `stock_margin` → `clickhouse_stock_margin`
  - `stock_suspend` → `clickhouse_stock_suspend`
  - `institutional_ratings` → `clickhouse_institutional_ratings`
  - `stock_announcements` → `clickhouse_stock_announcements`

## 连接端口与驱动

- Python/Native 客户端：TCP 9000（推荐）
- HTTP 接口：8123（Web/REST）
- 常见错误：误用 8123 作为 Python 客户端端口导致连接失败（见《接口系统测试验证完成报告》）
