> 本文已合并至 vNext：../../docs_vnext/70_报告存档/文档管理报告/Misc/FM-02_vNext文档去重覆盖率与跳转.md

# FM-02 vNext 文档去重覆盖率与跳转

最近更新：2025-09-11

目的
- 以“严格去重 + 覆盖率=100%”为门槛，为旧文档插入跳转占位，确保单一入口（docs_vnext/*）。

前置条件
- 导航与基础结构通过校验：`make docs-vnext-validate-nav`
- Python 环境可运行，已安装依赖（见 requirements.txt）

步骤
1) 生成清单与分块
   - 命令：`make docs-vnext-inventory`
   - 产物：`docs/dedup/docs_inventory.json`, `docs/dedup/docs_chunks.json`

2) 相似度聚类与冲突分析（严格阈值）
   - 命令：`make docs-vnext-cluster`
   - 产物：`docs/dedup/docs_clusters.json`, `docs/dedup/docs_conflicts.json`

3) 覆盖率计算（旧文档 → vNext）
   - 命令：`make docs-vnext-merge-check`
   - 产物：`docs/dedup/merge_map.json`, `docs/dedup/merge_coverage.json`, `docs/dedup/redirect_plan.json`
   - 判定：仅当 `merge_coverage.json` 中某旧文档 `all_covered=true` 才允许插入跳转

4) 跳转占位（Dry-run / Apply）
   - 预览：`make docs-vnext-redirect-dryrun`
   - 应用：`make docs-vnext-redirect-apply`
   - 占位头模板（自动插入页首）：
     > 本文已合并至 vNext：<target>
     > 状态：Merged | 覆盖率：100% | 合并工具：docs_merge_check.py | 时间：<fill-when-apply>
     > 溯源：merge_map: docs/dedup/merge_map.json | coverage: docs/dedup/merge_coverage.json

回滚
- 参见 `FM-01_审慎归档与回滚.md`；本操作仅在旧文档页首插入跳转文本，撤销可通过 Git 回滚。

注意事项
- 阈值：文本 0.98，代码 MD5 exact；如语句切分或格式差异导致误报，请补充 vNext 正文或落 ADR 说明弃置原因。
- 并行编辑：使用 `docs_vnext/LOCKS.yaml` 锁定主题/文件，避免冲突。

验收标准（DoD）
- 覆盖率报告齐全，跳转仅对 all_covered=true 的旧文档生效
- vNext 中存在对应页面且可从导航到达
- 变更在 PR 中附报告截图或摘要


