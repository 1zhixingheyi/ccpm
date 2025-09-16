> 本文已合并至 vNext：../../docs_vnext/70_报告存档/文档管理报告/Misc/FM-03_vNext文档校验与CI集成.md

# FM-03 vNext 文档校验与 CI 集成

目的
- 将 vNext 文档治理纳入 CI 质量门禁，阻止导航断链与低覆盖率的合并。

本地等效命令
- `make docs-vnext-validate`（校验导航、生成清单、聚类、覆盖率）
- 可选：`make docs-vnext-redirect-dryrun` 作为报告产物

GitHub Actions 建议步骤（示例片段）
```yaml
jobs:
  docs-vnext:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: '3.11' }
      - name: Install deps
        run: |
          python -m pip install -U pip
          pip install -r requirements.txt
      - name: Validate vNext docs
        run: |
          make docs-vnext-validate
      - name: Artifacts
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: docs-dedup
          path: |
            docs/dedup/docs_*.json
            docs/dedup/merge_*.json
            docs/dedup/redirect_plan.json
```

合并门禁建议
- PR 必须通过 `docs-vnext` 任务
- 若变更触及 `docs_vnext/导航.yaml` 或新增 vNext 页面，强制运行 `docs-vnext-validate`
- 跳转应用（apply）不在 CI 中执行，仅在人工确认后进行


