- 结构导航:
  - HOT（Redis） → ./HOT_Redis.md
  - WARM（ClickHouse） → ./WARM_ClickHouse.md
  - COOL（MySQL） → ./COOL_MySQL.md
  - COLD（MinIO） → ./COLD_MinIO.md
  - 跨层迁移与格式转换 → ./跨层迁移与格式转换.md

# 10.4 四层存储架构

## 简介
- 目标：按冷热分层管理数据，兼顾实时、分析、结构化与归档场景。
- 关键点：分区与TTL、读写分离、对象命名与格式、迁移与校验。

## 来源采纳摘要（待整理文档 → vNext）
- 数据库设计方案_2025-09-02.md
  - ClickHouse 分区/索引、MySQL 索引与命名规范，整合入 WARM/COOL 子文档
- 阶段二多专家评估报告_StorageLayer架构.md
  - “多层设计合理性”与业务适配建议，整合入各层及《跨层迁移与格式转换》
- 阶段二接口多层设计业务价值评估.md
  - 分层带来的查询与成本优化价值，整合入《跨层迁移与格式转换》

注：原文档已在页首标记跳转，详细条目拆分入子文档，避免重复。

