> 本文已合并至 vNext：../../docs_vnext/70_报告存档/文档管理报告/Misc/PROJECT_TREE_template.md

# 🌳 项目结构树

**项目**: {PROJECT_NAME}  
**架构类型**: {ARCHITECTURE_TYPE}  
**更新时间**: {UPDATE_DATE}  

## 📊 项目概览

```yaml
项目状态:
  总体进度: {OVERALL_PROGRESS}%
  当前阶段: "{CURRENT_PHASE}"
  关键里程碑: "{KEY_MILESTONE}"
  
架构统计:
  {LAYER_1}: {LAYER_1_PROGRESS}% ({COMPLETED_MODULES}/{TOTAL_MODULES} 模块)
  {LAYER_2}: {LAYER_2_PROGRESS}% ({COMPLETED_MODULES}/{TOTAL_MODULES} 模块)
  {LAYER_3}: {LAYER_3_PROGRESS}% ({COMPLETED_MODULES}/{TOTAL_MODULES} 模块)
  
技术债务:
  高优先级: {HIGH_DEBT_COUNT} 项
  中等优先级: {MEDIUM_DEBT_COUNT} 项
  低优先级: {LOW_DEBT_COUNT} 项
```

## 🏗️ {架构层级_1} ({LAYER_1_CODE})

### 📋 层级概览
```yaml
层级状态:
  完成度: {LAYER_1_PROGRESS}%
  模块总数: {TOTAL_MODULES_L1}
  已完成: {COMPLETED_MODULES_L1}
  进行中: {IN_PROGRESS_MODULES_L1}
  待开发: {PENDING_MODULES_L1}

技术栈:
  主要技术: ["{TECH_1}", "{TECH_2}", "{TECH_3}"]
  框架: ["{FRAMEWORK_1}", "{FRAMEWORK_2}"]
  工具: ["{TOOL_1}", "{TOOL_2}"]
```

### 🎯 核心模块任务

#### 📦 {模块名称_1} (`{MODULE_PATH_1}`)
```yaml
模块状态:
  进度: {MODULE_PROGRESS}%
  状态: "{MODULE_STATUS}" # 待开发/进行中/已完成/暂停/重构中
  优先级: "{PRIORITY}" # P0/P1/P2
  负责人: "{ASSIGNEE}"
  deadline: "{DEADLINE}"

技术要点:
  核心功能: "{CORE_FUNCTION}"
  API接口: "{API_COUNT} 个接口"
  数据模型: "{MODEL_COUNT} 个模型"
  测试覆盖: "{TEST_COVERAGE}%"

关键任务:
  - [ ] {TASK_1} (P{PRIORITY_1}) - {DESCRIPTION_1}
  - [ ] {TASK_2} (P{PRIORITY_2}) - {DESCRIPTION_2}
  - [x] {COMPLETED_TASK} (P{PRIORITY_3}) - {COMPLETION_NOTE}

依赖关系:
  前置条件: ["{DEPENDENCY_1}", "{DEPENDENCY_2}"]
  影响模块: ["{AFFECTED_MODULE_1}", "{AFFECTED_MODULE_2}"]
  
质量标准:
  代码质量: pylint > {PYLINT_SCORE}
  测试覆盖: > {TEST_THRESHOLD}%
  文档完整: 100%公共接口
  性能要求: "{PERFORMANCE_REQUIREMENT}"
```

#### 📦 {模块名称_2} (`{MODULE_PATH_2}`)
```yaml
模块状态:
  进度: {MODULE_PROGRESS_2}%
  状态: "{MODULE_STATUS_2}"
  优先级: "{PRIORITY_2}"

关键任务:
  - [ ] {MODULE_2_TASK_1}
  - [ ] {MODULE_2_TASK_2}

技术挑战:
  主要难点: "{TECHNICAL_CHALLENGE}"
  解决方案: "{SOLUTION_APPROACH}"
  风险评估: "{RISK_LEVEL}" # 高/中/低
```

## 🏗️ {架构层级_2} ({LAYER_2_CODE})

### 📋 层级概览
```yaml
层级状态:
  完成度: {LAYER_2_PROGRESS}%
  当前重点: "{LAYER_2_FOCUS}"
  
关键接口:
  对外接口: {EXTERNAL_API_COUNT} 个
  内部接口: {INTERNAL_API_COUNT} 个
  数据接口: {DATA_API_COUNT} 个
```

### 🎯 核心模块任务

#### 📦 {L2_模块名称_1} (`{L2_MODULE_PATH_1}`)
```yaml
模块状态:
  进度: {L2_MODULE_PROGRESS}%
  状态: "{L2_MODULE_STATUS}"
  
核心任务:
  - [ ] {L2_TASK_1} - {L2_DESCRIPTION_1}
  - [ ] {L2_TASK_2} - {L2_DESCRIPTION_2}
  
架构要点:
  设计模式: "{DESIGN_PATTERN}"
  集成方式: "{INTEGRATION_METHOD}"
  扩展性: "{SCALABILITY_DESIGN}"
```

## 🏗️ {架构层级_3} ({LAYER_3_CODE})

### 📋 层级概览
```yaml
层级状态:
  完成度: {LAYER_3_PROGRESS}%
  关键服务: {CRITICAL_SERVICES_COUNT} 个
  
服务状态:
  运行中: {RUNNING_SERVICES}
  待部署: {PENDING_SERVICES}
  维护中: {MAINTENANCE_SERVICES}
```

## 🗄️ 数据存储架构 (如适用)

### 📊 存储层状态
```yaml
存储架构: "{STORAGE_ARCHITECTURE}" # 如：四层存储/三层存储/单一数据库
存储组件:
  {STORAGE_1}: "{STATUS_1}" # 如: Redis: "正常运行"
  {STORAGE_2}: "{STATUS_2}" # 如: MySQL: "需要优化"
  {STORAGE_3}: "{STATUS_3}" # 如: MinIO: "待配置"

数据流状态:
  数据同步: {SYNC_STATUS}
  备份状态: {BACKUP_STATUS}
  监控覆盖: {MONITOR_COVERAGE}%
```

### 🎯 存储相关任务
- [ ] {STORAGE_TASK_1} (P{PRIORITY}) - {STORAGE_DESCRIPTION_1}
- [ ] {STORAGE_TASK_2} (P{PRIORITY}) - {STORAGE_DESCRIPTION_2}

## 📈 项目里程碑

### 🎯 当前阶段: {CURRENT_MILESTONE}
```yaml
阶段目标: "{MILESTONE_GOAL}"
预计完成: {TARGET_DATE}
完成标准:
  - {COMPLETION_CRITERIA_1}
  - {COMPLETION_CRITERIA_2}
  - {COMPLETION_CRITERIA_3}

关键交付物:
  - {DELIVERABLE_1}: {STATUS_1}
  - {DELIVERABLE_2}: {STATUS_2}
  - {DELIVERABLE_3}: {STATUS_3}
```

### 📅 未来规划
1. **下一里程碑**: {NEXT_MILESTONE} (预计: {NEXT_DATE})
2. **中期目标**: {MID_TERM_GOAL} (目标: {MID_TERM_DATE})
3. **最终目标**: {FINAL_GOAL} (目标: {FINAL_DATE})

## 🚨 风险和问题追踪

### ⚠️ 高优先级风险
- **风险1**: {HIGH_RISK_1} 
  - 影响: {IMPACT_1}
  - 缓解措施: {MITIGATION_1}
- **风险2**: {HIGH_RISK_2}
  - 影响: {IMPACT_2}
  - 缓解措施: {MITIGATION_2}

### 📋 技术债务
- **债务1**: {TECH_DEBT_1}
  - 优先级: {DEBT_PRIORITY_1}
  - 预计工作量: {ESTIMATED_EFFORT_1}
- **债务2**: {TECH_DEBT_2}
  - 优先级: {DEBT_PRIORITY_2}
  - 预计工作量: {ESTIMATED_EFFORT_2}

## 📊 质量指标

### 🧪 测试指标
```yaml
测试覆盖率:
  单元测试: {UNIT_TEST_COVERAGE}%
  集成测试: {INTEGRATION_TEST_COVERAGE}%
  端到端测试: {E2E_TEST_COVERAGE}%
  
质量门控:
  代码质量: {CODE_QUALITY_SCORE}/10
  安全扫描: {SECURITY_SCORE}/10
  性能基准: {PERFORMANCE_SCORE}/10
```

### 📈 性能指标
```yaml
关键指标:
  响应时间: P95 < {RESPONSE_TIME_TARGET}ms
  吞吐量: > {THROUGHPUT_TARGET} req/s
  可用性: > {AVAILABILITY_TARGET}%
  错误率: < {ERROR_RATE_TARGET}%
```

---

## 📋 使用说明

### 🎯 文件维护原则
1. **及时更新**: 模块状态变化时立即更新
2. **详细记录**: 任务完成后补充实施细节
3. **风险管控**: 新风险及时添加到追踪列表
4. **质量保证**: 定期审查指标和目标达成情况

### 💡 高效使用方法
1. **任务规划**: 基于模块状态和优先级制定工作计划
2. **进度跟踪**: 定期更新模块进度和完成标记
3. **依赖管理**: 关注前置条件，合理安排开发顺序
4. **质量控制**: 参考质量标准，确保交付质量

### 🔄 与其他文件协作
- **CLAUDE_MAIN.md**: 从这里获取详细任务，更新到主控台状态
- **WORKFLOW_GUIDE.md**: 参考具体实施方法和最佳实践
- **多专家决策**: 重要模块开发必须启动专家审核流程

---

*模板版本: v1.0 | 创建日期: 2025-09-01 | 适用范围: 所有claude_workspace项目*
