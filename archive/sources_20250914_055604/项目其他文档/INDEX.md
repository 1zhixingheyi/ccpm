> 本文已合并至 vNext：../../docs_vnext/70_报告存档/文档管理报告/Misc/INDEX.md

# 归档候选清单（Dry-run）

最近生成：2025-09-10 17:05（清单，仅供确认；未移动任何文件）
对应清单：`backup/MANIFEST_20250910_170500_dryrun.json`

- 目的：减少主目录噪音，提升上手速度，同时保留可追溯性
- 策略：审慎归档（可再生成/一次性产物先行）；源码/配置/测试源码保持原位
- 迁移方式：待确认后小批量执行，并生成可回滚 MANIFEST（已迁移版）

## 分类与建议

- coverage_artifacts（构建/测试产物）
  - 建议：移动到 `backup/<执行日期>/coverage/`
- test_outputs（测试运行生成物）
  - 建议：移动到 `backup/<执行日期>/tests_outputs/`
- root_temp_and_reports（一次性/诊断/报告/临时产物）
  - 建议：移动到 `backup/<执行日期>/root_reports/`
- root_oneoff_scripts_docs（一次性测试脚本/报告）
  - 建议：优先迁至 `tests/smoke/`（脚本）或 `backup/<执行日期>/docs/`（报告），需确认
- l_storage_reports_and_artifacts（L_STORAGE 报告/一次性产物）
  - 建议：移动到 `backup/<执行日期>/l_storage_reports/`
- directories_to_archive（历史备份/审查目录）
  - 建议：整体移动到 `backup/<执行日期>/dirs/`，需确认无外部依赖
- review_later（暂留）
  - 建议：暂不移动，后续根据使用习惯选择保留/迁移

## 后续流程

1) 你勾选需要迁移的条目（可在 JSON 中标注），或直接在此 INDEX.md 下添加“同意迁移”清单。
2) 我按勾选项小批量迁移，生成 `MANIFEST_<日期>_apply.json` 与回滚脚本。
3) 观察期（7-14天）：如发现外部任务路径依赖受影响，按 MANIFEST 回滚。

备注：任何被代码 import/读取的固定路径文件，迁移前将进行引用扫描与你的二次确认。


