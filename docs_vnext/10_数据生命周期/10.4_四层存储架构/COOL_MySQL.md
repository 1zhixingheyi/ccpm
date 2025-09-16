# COOL 层（MySQL）

- 用途：低变更结构化数据、元数据
- 约束：主键/外键/唯一索引
- 规范：表名前缀、命名风格与枚举对齐
- 读写：主从读写分离与查询优化

## 表前缀规范与示例（采纳：表名前缀标准化完成报告）

- 规范：MySQL 表使用前缀 `mysql_`，与存储类型强绑定。
- 示例映射：
  - `stock_holder_trade` → `mysql_stock_holder_trade`
  - `stock_margin` → `mysql_stock_margin`
  - `stock_suspend` → `mysql_stock_suspend`
  - `institutional_ratings` → `mysql_institutional_ratings`
  - `stock_announcements` → `mysql_stock_announcements`
