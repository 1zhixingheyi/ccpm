# 06 工作流 - 入口

规范与流程：
- FM-01/02/03（见 90_文档治理）
- 批处理工作流 → ./批处理/
  - BATCH_MANAGEMENT_GUIDE.md
  - batch_plan_20250906_0045.md
  - batch_execution_summary_20250906_0048.md
- 工具与脚本 → 见 90.3 管理脚本

推荐阅读路径
1) 批处理指南（BATCH_MANAGEMENT_GUIDE）
2) 批处理计划（batch_plan_...）
3) 执行小结（batch_execution_summary_...）

## 发布与变更管理（必要信息）
- 分支策略：main（稳定）/ develop（集成）/ feature/*（专题）
- 提交流程：PR + CI 门禁（lint/测试/文档校验）
- 变更审查：FM-02（去重与跳转）、FM-03（校验与CI）

## 事件与演练
- 事件响应：分级S1/S2/S3；沟通与回溯模板
- 故障演练：数据源故障、路由切换、存储降级
