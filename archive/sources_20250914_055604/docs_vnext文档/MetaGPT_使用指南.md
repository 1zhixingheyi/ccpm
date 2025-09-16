> 本文已合并至 vNext：../../docs_vnext/07_开发首页/工具/MetaGPT_使用指南.md

# MetaGPT 使用指南（lianghuakaifa_v2）

本指南说明如何在本仓库中使用 MetaGPT 辅助完成需求分析、架构重构与功能交付。

## 前置准备
- 设置环境变量（至少其一）：
  - Windows PowerShell: `$env:OPENAI_API_KEY='sk-...'`
  - 或 `$env:ANTHROPIC_API_KEY='...'`
- 可选：
  - `$env:LLM_PROVIDER='openai'|'anthropic'|'azure_openai'|'openai_compatible'`
  - `$env:LLM_MODEL='gpt-4o-mini'`（或其他所支持的模型）

## 快速开始
- 运行入口：`make metagpt`
- 打开 Playbook：
  - 需求分析与产品设计：`make metagpt-design`
  - 架构评审与重构：`make metagpt-refactor`
  - 功能交付：`make metagpt-feature`

## 配置说明
- 配置文件：`MetaGPT/config/metagpt.yaml`
  - 不要在仓库中写入明文密钥，使用环境变量注入。
  - `repo_context_files` 会作为上下文优先被提供。

## 工作建议
- 小步提交：保持改动聚焦、易回滚
- 覆盖测试：对新增或高风险路径补充测试
- 对齐架构：遵循 L_GATEWAY / L_SERVICE / L_STORAGE 既有边界
- 文档更新：为重要改动补充 docs 与 README 片段

## 常见问题（FAQ）
- Q: 没有安装 MetaGPT 库也能用吗？
  - A: 当前脚本不会主动联网拉包，只做本地配置与流程引导；如需与具体框架联动，可后续在 `MetaGPT/run_metagpt.py` 中按需接入。
- Q: 使用哪个模型？
  - A: 默认 `gpt-4o-mini`（可通过环境变量覆盖）。


