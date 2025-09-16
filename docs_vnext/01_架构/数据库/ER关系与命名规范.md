# ER 关系与命名规范（必要信息）

## 关系概要
- stock_basic 1..N → stock_daily（同一 symbol 多日）
- stock_basic 1..N → announcements
- stock_basic 1..N → financials（period 维度）

## 命名规范
- 表前缀：mysql_*/clickhouse_*
- 主键命名：复合主键按时间优先（symbol, trade_date）
- 字段命名：snake_case，语义明确（trade_date, source_tag）
- 时间：date/datetime 明确；时区统一 Asia/Shanghai
- 单位：金额/数量字段单位固定并在列注释说明

