> 本文已合并至 vNext：../../docs_vnext/02_规划/PROJECT_EXECUTION_PLAN.md

# 项目执行计划（滚动更新）

最近更新: 2025-09-10 21:30
计划周期: 连续滚动（按周拆分、按日校验）
适用范围: 整个仓库（各模块子计划仍放在对应模块的 `MODULE_REFACTOR_GUIDE.yaml`）

---

## 一、维护规则（必须遵守）

- 单一权威与一致性
  - 本文档是“项目级计划”的唯一权威源；模块级细化计划在模块根目录的 `MODULE_REFACTOR_GUIDE.yaml`。
  - 若项目级与模块级冲突：先以项目级为准评估，再同步更新模块级，保持一致。

- 变更与授权
  - 重要调整（范围、里程碑、接口标准、验收口径）需先征求负责人/协作方同意（含 Claude/GPT-5 协作人）。
  - 变更需记录：日期、动因、影响范围、回滚方式。

- 更新频率与节奏
  - 每日两次小更新（上午开工前、收工后），每周一次大回顾（周末/周一）。
  - 任何任务开始前与完成后，必须同步更新“任务状态与验收证据”。

- 完成定义（DoD）
  - 有运行结果（可被复现的命令/URL/截图/日志）；
  - 有自动化或脚本化验证（优先 pytest 或最小脚本）；
  - 有文档落点（链接到具体文件/接口路径）；
  - 通过 CLAUDE.md 质量门禁（类型、风格、层次依赖、降级策略）。

- 反复验证机制
  - 遵循“3次尝试停止规则”：同一问题最多连续尝试3次，失败后复盘与改道；
  - 每个里程碑设“最小可验证闭环”（能在本地跑通、可观察、可降级）。

- 协作约定
  - 多智能体并行（Claude/GPT-5）：按“可靠性优先度原则”分配任务；若出现风格或接口割裂、统一性风险升高，则回退为“单智能体主导 + 另一方辅助审查”。
  - 约定提交规范（Conventional Commits）与代码风格（Black/isort/mypy/flake8），见 CLAUDE.md。

---

## 二、里程碑（Milestones）

- M1 最小运行闭环（服务可起、健康可观测）
  - 产出：`uvicorn main:app` 可启动；`GET /`、`/health`、`/info` 可返回；健康度具备 healthy/degraded 判定。
  - 验收：命令/URL + 返回样例截图或日志。

- M2 四层存储基本稳定（≥3/4 可用，故障可降级）
  - 产出：Redis/ClickHouse/MySQL/MinIO 连通率 ≥75%，异常可降级不致崩溃；健康检查聚合正确。
  - 验收：`/health` 返回 degraded/healthy；日志含失败原因与降级路径。

- M3 冒烟测试与文档首页
  - 产出：tests/ 最小冒烟集（启动、健康、存储连通）；`docs/开发首页.md`（启动/排错/冒烟）。
  - 验收：本地一条命令跑冒烟；文档可指导新人在10分钟内起服务。

- M4 服务层最小业务路径
  - 产出：一个从网关→服务→适配器→存储的薄路径（含回退）；
  - 验收：具备可回放的 E2E 示例与日志证据。

---

## 三、本周计划（W1，滚动修订）

说明：若你尚未安装 make/poetry，则优先使用 Python 直接命令；Windows/WSL 环境允许使用 WSL2 的 ClickHouse 自启动策略。

1) 规范对齐 + 任务盘点（D1）
   - 目标：冻结“北极星目标”、收敛当前任务；避免继续发散。
   - 交付：本计划文档已创建并入库；任务清单（如下“看板”）初始化。
   - 验收：本文件更新记录+任务清单状态=已初始化。

2) 收拢临时/备份/诊断文件（D2）
   - 目标：把临时/备份/诊断型文件集中归档，给干净入口让新人最快上手。
   - 动作：在 `backup/YYYYMMDD/` 建子目录移动零散文件；为每次归档生成 `backup/INDEX.md` 索引。
   - 验收：仓库根目录仅保留必要入口与模块目录；索引可查找历史文件。

3) 打通“配置→健康检查”最小闭环（D3，P0）
   - 目标：统一从 `config/configuration_manager.py` 取配置；`/health` 汇总各层健康状态并支持降级。
   - 动作：
     - 启动服务：`python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000`
     - 配置摘要：`python config/configuration_manager.py`（打印四层配置有效性）
     - 校验端点：`GET /`、`/health`、`/info`
   - 验收：日志无阻断错误；/health 可返回 healthy/degraded/unhealthy；MinIO/ClickHouse 异常不阻断服务。

4) L_STORAGE 连通性与降级策略（D4，P0）
   - 目标：四层存储≥3/4可用，连通失败能降级并在日志中给出明确原因。
   - 动作：
     - Redis：本地直连 ping
     - ClickHouse：HTTP 8123 与 TCP 9000 至少一个通；WSL2 服务可通过数据库启动管理器拉起
     - MySQL：`SELECT 1` 检查
     - MinIO：列出 buckets（失败时降级并提示修复脚本）
   - 验收：`/health` 聚合正确；日志记录每一类异常及建议。

5) 最小冒烟测试与测试入口（D5）
   - 目标：新增冒烟测试套件（启动、健康、三层连通），便于快速验证。
   - 动作：在 `tests/` 新增 `smoke/` 并添加 API/健康/存储探活用例；为 Windows 无 poetry 环境提供直接 Python 脚本。
   - 验收：一条命令触发冒烟；CI/本地均可运行（本地优先）。

6) 文档首页与新人路径（D6-D7）
   - 目标：低门槛上手与排错索引。
   - 动作：新增 `docs/开发首页.md`，涵盖：启动、常见错误、数据库端口与账号、冒烟测试、FAQ。
   - 验收：新人10分钟内可跑通 `/`、`/health`、`/info`。

---

## 四、看板（任务清单）

- P0｜M1 最小闭环可运行
  - 起服务 + 三端点健康：进行中（已可在本地起服务与访问端点；无外部依赖时可降级为 degraded）
  - 配置摘要与降级：进行中（统一配置可打印；异常走降级路径并记录日志）

- P0｜M2 四层存储基本稳定
  - Redis 连通：待开始
  - ClickHouse（WSL2）连通：待开始
  - MySQL 连通：待开始
  - MinIO 连通：待开始
  - 降级策略与日志：进行中（/health 已按比例计算 healthy/degraded/unhealthy）

- P1｜M3 冒烟测试与文档
  - tests/smoke 用例：已完成最小集（tests/smoke/test_smoke_endpoints.py）
  - docs/开发首页：进行中（已创建骨架，后续补充排错示例与截图）

- P2｜M4 服务层薄路径
  - 网关→服务→适配器→存储：待开始

说明：状态仅在本文档维护（进行中/已完成/阻塞+原因）。

---

## 五、验证清单（每次演练必须通过）

1) 配置摘要
   - 命令：`python config/configuration_manager.py`
   - 预期：四层配置“有效/无效”摘要；无堆栈错误

2) 服务启动
   - 命令：`python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000`
   - 预期：日志出现“所有层级服务启动完成”；无致命异常

3) 健康端点
   - URL：`GET /`、`GET /health`、`GET /info`
   - 预期：JSON 返回；/health 聚合 healthy/degraded/unhealthy

4) 存储连通（至少3/4）
   - Redis：PING
   - MySQL：`SELECT 1`
   - ClickHouse：HTTP 8123 或 TCP 9000 任一可用
   - MinIO：list_buckets（失败可降级）

5) 日志质量
   - 预期：失败原因清晰、修复建议可执行（端口、账号、脚本路径）

---

## 六、分工策略（Claude & GPT‑5）

- 原则：可靠性优先度 > 并行度；统一性若受威胁，立即合并为单主导智能体。

- 任务倾向分配（建议，按当下性能与可重复性）
  - GPT‑5：机械化、可重复、对一致性要求极高的任务（配置连通性、健康检查实现、冒烟脚本、CI脚本、格式化/类型/静态检查修复）。
  - Claude：跨层梳理、架构与文档、接口标准化、策略性重构、风险评估与降级设计。

- 协同方式
  - 项目级计划（本文）由主导智能体维护，另一方在 PR/变更前查阅并评论；
  - 模块级计划在各自模块的 `MODULE_REFACTOR_GUIDE.yaml` 维护，并在合并前与本文对齐；
  - 冲突出现→以统一性为先，暂停并行，完成一致化再恢复分工。

---

## 七、风险与对策（优先处理）

- Windows/WSL2 兼容性（ClickHouse）
  - 现状：WSL 自启动策略可能受限于本地权限与发行版状态；
  - 对策：失败则回退到 HTTP 探活；必要时改为手动启动并记录端口映射。

- 端口占用/账号口令不一致
  - 对策：在配置摘要与日志中输出明确端口与账号；提供一键修复脚本链接。

- 多智能体风格不一致
  - 对策：使用 CLAUDE.md 的风格约束；若冲突立即收敛为单主导。

---

## 八、度量与报告

- 每日进展（8:30/18:30 更新）：
  - M1/M2/M3 完成度（%），阻塞项与下一步；
  - 最近一次 `/health` 汇总结果与关键错误样例；
  - 最近一次冒烟测试结论。

- 周报（周末/周一）：
  - 里程碑完成情况、返工与原因、风险展望。

---

附：当前已完成/在做（滚动）

- 已完成：
  - 创建本项目级计划文档；
  - 修复 `main.py` 中数据库自启动接口调用不当与 MinIO 配置覆盖问题（消除启动与健康检查的潜在阻断）；
  - 审慎归档（第1批）：coverage_artifacts、test_outputs、root_temp_and_reports（含回滚脚本）；
  - 迁移一次性脚本/报告：根目录脚本至 `tests/smoke/`，报告至 `backup/docs/`；
  - 新增最小冒烟测试：`tests/smoke/test_smoke_endpoints.py`（无外部依赖，验证 /、/info、/health）。

- 在做：
  - 打通“配置→健康检查”的最小闭环与日志降级路径（补充 /health 细节字段与修复建议）；
  - 完成 `docs/开发首页.md` 初版并加入常见问题/回滚说明。

---

## 进度更新（2025-09-10 19:55）

- 归档：完成 coverage_artifacts、test_outputs、root_temp_and_reports 三类迁移；已生成 MANIFEST 与回滚脚本。
- 结构清理：根目录一次性脚本迁至 `tests/smoke/`；报告迁至 `backup/docs/`。
- 冒烟测试：新增最小测试，启动与端点可在无外部依赖情况下通过（degraded 可接受）。
- 下一步：
  - /health 增强：逐项输出 Redis/MySQL/ClickHouse/MinIO 明细与修复建议（details 字段）。
  - 文档：完善 `docs/开发首页.md`，给出一键验证与排错路径。

---

## 进度更新（2025-09-10 21:30）

- 健康检查：/health 已返回 per-service 细节（status/error/suggestion/latency_ms）；聚合与降级策略保持；
- 冒烟：新增“真连通冒烟” tests/smoke/test_storage_live.py（默认跳过，LIVE_STORAGE_SMOKE=1 时运行，要求四层均 healthy）；
- 文档：开发首页新增“真连通冒烟（可选）”段落与常见问题指引；
- 下一步：
  - 安全：.env 脱敏与模板化（已排期，暂不执行）；
  - 观测：在 /health 返回中追加 checked_at 与 timeout_ms（如有必要）。

---

## 文档治理进度（Workflows）

- 新增工作流（文件管理）：`docs_vnext/06_工作流/FM-01_审慎归档与回滚.md`（状态：Active）
- 适配矩阵：`docs_vnext/06_工作流/适配矩阵.md` 已建立并收录 FM-01
- 后续：筛选 1–2 个涉及“启动/排错/部署”的工作流做 Needs‑Adapt 试点，生成适配差异与回滚路径

---

## vNext 文档入口

- 新文档根：`docs_vnext/`（与旧文档隔离，不混放）
- 导航：`docs_vnext/导航.yaml`
- 总览：`docs_vnext/00_总览/首页.md`
- 治理：`docs_vnext/治理规范.md`


---

## 九、任务分解与里程碑计划（详细）

标注：M<里程碑>-S<序号>；ETA 为工作量预估（以人天/人小时计），按并行度与依赖关系滚动修订。

- M1 最小运行闭环
  - M1-S1 健康检查细节增强（details 字段：Redis/MySQL/ClickHouse/MinIO 明细+修复建议）
    - Owner: GPT‑5｜Mode: parallel｜ETA: 0.5d｜验收：/health JSON 包含 per-service details 与建议
  - M1-S2 统一日志建议文案（失败原因→可执行建议，含端口/账号/脚本路径）
    - Owner: Claude｜Mode: parallel｜ETA: 0.5d｜验收：日志样例覆盖四类存储
  - M1-S3 冒烟稳定性校验（在无外部依赖时保持 100% 通过）
    - Owner: GPT‑5｜Mode: parallel｜ETA: 0.25d｜验收：pytest tests/smoke 通过

- M2 四层存储基本稳定
  - M2-S1 Redis 实测（PING，连接超时与错误分类）
    - Owner: GPT‑5｜Mode: parallel｜ETA: 2h｜验收：/health details.redis=healthy 或附错误
  - M2-S2 MySQL 实测（SELECT 1，连接池/超时配置检查）
    - Owner: GPT‑5｜Mode: parallel｜ETA: 2h｜验收：/health details.mysql=healthy 或附错误
  - M2-S3 ClickHouse 实测（HTTP 8123 + TCP 9000，WSL 回退策略）
    - Owner: GPT‑5｜Mode: parallel｜ETA: 3h｜验收：/health details.clickhouse=healthy 或附错误
  - M2-S4 MinIO 实测（list_buckets，secure/端口/凭证校验）
    - Owner: GPT‑5｜Mode: parallel｜ETA: 3h｜验收：/health details.minio=healthy 或附错误
  - M2-S5 降级策略巩固（≥3/4 可用→degraded；<3/4→unhealthy）
    - Owner: Claude｜Mode: parallel｜ETA: 2h｜验收：/health 聚合计算与日志一致

- M3 冒烟测试与文档
  - M3-S1 完成开发首页（截图/示例输出/常见错误）
    - Owner: Claude｜Mode: parallel｜ETA: 0.5d｜验收：新人 10 分钟跑通三端点
  - M3-S2 扩充冒烟（核心 API 1–2 条薄路径探活）
    - Owner: GPT‑5｜Mode: parallel｜ETA: 0.5d｜验收：tests/smoke 新增用例通过

- M4 服务层薄路径
  - M4-S1 选定薄路径（网关→服务→适配器→存储）与最小实现
    - Owner: 单负责人（锁定）｜Mode: single｜ETA: 1–2d｜验收：E2E 样例 + 日志

---

## 十、Assignments & Locks（负责人与上锁项）

- 上锁项（统一性高风险，单负责人串行）：
  - 配置命名/环境变量约定（Lock: Claude，直到完成 M2-S5）
  - 服务层薄路径的接口与数据结构（Lock: Claude，直到完成 M4-S1）

- 并行项（可靠性优先度高、可重复）：
  - /health 细节增强与连通性实测（Owner: GPT‑5）
  - 冒烟测试与 CI 脚本（Owner: GPT‑5）
  - 文档与排错指南（Owner: Claude）

每日同步：开工/收工在本文“进度更新”追加一行，PR 必须引用对应任务编号（如 M1-S1）。

---

## 十一、指令清单（你来发指令）

- 执行某任务：
  - 指令示例：「执行 M1-S1」或「执行 M2-S3 与 M2-S4」
- 查看当前进度：
  - 指令示例：「更新看板」或「汇报今日进展」
- 调整分工或上锁：
  - 指令示例：「将 M4-S1 上锁给 Claude 至周五」
- 回滚归档某一批次：
  - 指令示例：「回滚 20250910_193237」

注：收到指令后，我会更新本文档相应章节与状态，并开始实施或回滚。

