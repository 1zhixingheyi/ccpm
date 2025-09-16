> 本文已合并至 vNext：../../docs_vnext/06_工作流/批处理/BATCH_MANAGEMENT_GUIDE.md

# 基于相关性的分批Git管理指南

**版本**: v1.0  
**创建时间**: 2025-09-05  
**适用范围**: lianghuakaifa_v2五层架构项目  
**核心原则**: 方案计划驱动 + 相关性智能分批

---

## 🎯 核心理念

### 方案计划驱动开发
根据更新的CLAUDE.md要求，本项目严格执行方案计划驱动开发：
- **🚨 强制要求**: 所有开发必须基于详细的MODULE_REFACTOR_GUIDE.yaml
- **授权调整机制**: 方案调整需获得用户授权后立即更新文档
- **立即提交要求**: 重要计划节点完成后必须立即Git提交

### 智能分批策略
基于文件变更相关性和五层架构依赖关系的智能分批：
- **相关性分析**: 自动识别文件间依赖关系
- **风险评估**: 基于历史数据和架构规则评估分批风险
- **优先级排序**: 方案计划 > 基础设施 > 层级内部 > 跨层协调

---

## 🛠️ 工具套件概览

### 核心工具组件
```
scripts/git_modular_tools/
├── correlation_based_batch_manager.py    # 智能分批管理器
├── plan_driven_git_workflow.sh          # 方案计划驱动工作流
├── batch_commit_analyzer.py             # 历史分批分析器
├── git_history_analyzer.py              # Git历史演进分析
├── git_branch_manager.py                # 分支管理器
└── git_modular_helper.sh                # 命令行助手
```

### 配置和报告
```
scripts/git_modular_tools/
├── branch_config.json                   # 分支配置
├── reports/                             # 分析报告目录
│   ├── batch_plan_*.md                  # 分批计划报告
│   ├── batch_analysis_*.md              # 历史分析报告
│   └── module_dependencies.md           # 模块依赖图
└── branch_info/                         # 分支信息存储
```

---

## 🚀 快速开始

### 1. 环境准备
```bash
# 确保工具脚本有执行权限
chmod +x scripts/git_modular_tools/*.sh

# 验证Python依赖
python3 -c "import json, subprocess, pathlib; print('✅ 依赖检查通过')"

# 验证Git状态
git status
```

### 2. 初始化分批管理
```bash
# 初始化Git模块化管理
./scripts/git_modular_tools/git_modular_helper.sh init

# 分析当前变更相关性
python3 scripts/git_modular_tools/correlation_based_batch_manager.py --analyze
```

### 3. 执行智能分批提交
```bash
# 预览分批计划
python3 scripts/git_modular_tools/correlation_based_batch_manager.py --create-batches --dry-run

# 执行分批提交
python3 scripts/git_modular_tools/correlation_based_batch_manager.py --execute
```

---

## 📋 详细使用指南

### 方案计划驱动工作流

#### 步骤1: 验证方案计划
```bash
# 验证特定层级的方案计划完整性
./scripts/git_modular_tools/plan_driven_git_workflow.sh validate storage

# 检查所有层级
for layer in ui gateway service adapter storage; do
    ./scripts/git_modular_tools/plan_driven_git_workflow.sh validate $layer
done
```

#### 步骤2: 创建方案计划分支
```bash
# 为特定功能创建方案计划分支
./scripts/git_modular_tools/plan_driven_git_workflow.sh create-branch storage cache-optimization
```

#### 步骤3: 方案计划驱动提交
```bash
# 按照方案计划提交变更
./scripts/git_modular_tools/plan_driven_git_workflow.sh commit storage feat "实现Redis缓存优化"

# 详细提交信息将自动生成，包含：
# - 方案计划关联
# - 影响范围说明
# - 质量验证结果
```

### 智能分批管理

#### 相关性分析
```bash
# 分析文件变更相关性
python3 scripts/git_modular_tools/correlation_based_batch_manager.py --analyze

# 输出示例：
# 📊 发现 25 个文件变更
#   M L_STORAGE/hot_storage/services/cache_manager.py (L_STORAGE/hot_storage)
#   M L_STORAGE/cool_storage/services/mysql_service.py (L_STORAGE/cool_storage)
#   D L_STORAGE/hot_storage/interfaces/cache_interface.py (L_STORAGE/hot_storage)
```

#### 创建分批计划
```bash
# 生成智能分批计划
python3 scripts/git_modular_tools/correlation_based_batch_manager.py --create-batches

# 查看生成的分批报告
ls scripts/git_modular_tools/reports/batch_plan_*.md
```

#### 执行分批提交
```bash
# 预览模式（不实际提交）
python3 scripts/git_modular_tools/correlation_based_batch_manager.py --execute --dry-run

# 实际执行分批提交
python3 scripts/git_modular_tools/correlation_based_batch_manager.py --execute
```

### 历史分析和优化

#### 提交历史分析
```bash
# 分析最近90天的提交模式
python3 scripts/git_modular_tools/batch_commit_analyzer.py --days 90

# 分析特定时间段
python3 scripts/git_modular_tools/batch_commit_analyzer.py --days 30
```

#### Git历史演进分析
```bash
# 分析模块演进历史（用于5D重构分析法的D1深度分析）
python3 scripts/git_modular_tools/git_history_analyzer.py --module L_STORAGE --output reports
```

---

## 🎯 分批策略详解

### 分批优先级体系

#### 1. 方案计划批次 (优先级: 1)
**触发条件**:
- MODULE_REFACTOR_GUIDE.yaml文件变更
- 同模块核心文件 (README.md, __init__.py)

**处理策略**:
```bash
# 自动识别并优先处理
批次ID: B001_PLAN
类型: plan_driven
风险等级: high
执行时间: 30-45分钟
```

**提交格式**:
```
plan(storage): 更新存储层重构方案计划

详细说明:
- 完成 L_STORAGE 层相关功能开发和优化
- 严格按照 MODULE_REFACTOR_GUIDE.yaml 方案计划执行
- 涉及 8 个文件的修改和完善
- 所有变更已通过质量门禁检查

相关文档: L_STORAGE/MODULE_REFACTOR_GUIDE.yaml
影响范围: L_STORAGE 层级内部组件
```

#### 2. 基础设施批次 (优先级: 2)
**包含文件**:
- __init__.py 文件
- configuration_manager.py
- 配置文件 (.env, config/)

**处理策略**:
```bash
批次ID: B002_INFRA
类型: infrastructure
依赖: B001_PLAN
风险等级: medium
```

#### 3. 层级内部批次 (优先级: 3-7)
**按组件相关性排序**:
1. interfaces/ → models/ → services/ → utils/ → tests/

**分层处理**:
```bash
# L_STORAGE层示例
批次ID: B003_STORAGE
类型: layer_internal
文件: L_STORAGE/hot_storage/, L_STORAGE/cool_storage/
风险等级: high (存储层)
```

#### 4. 跨层协调批次 (优先级: 9)
**触发条件**:
- 存储层变更影响适配器层和服务层
- 服务层变更影响网关层和UI层

**处理策略**:
```bash
批次ID: B900_CROSS
类型: cross_layer
依赖: [B003, B004, B005]  # 相关层级批次
风险等级: high
执行时间: 45-60分钟
```

### 风险评估矩阵

| 变更类型 | 文件数量 | 跨层影响 | 风险等级 | 建议策略 |
|---------|---------|---------|---------|---------|
| MODULE_REFACTOR_GUIDE.yaml | 1-3 | 否 | High | 立即单独提交 |
| L_STORAGE/* | 任意 | 是 | High | 分批+完整测试 |
| L_SERVICE/* | 5+ | 是 | Medium | 分批+集成测试 |
| __init__.py | 多个 | 是 | Medium | 基础设施批次 |
| 单层interfaces/ | 3-8 | 否 | Low | 合并批次 |

---

## 🔧 高级功能

### 自定义分批规则

#### 编辑相关性规则
```python
# 在 correlation_based_batch_manager.py 中自定义规则
correlation_rules = {
    "plan_driven": {
        "MODULE_REFACTOR_GUIDE.yaml": {
            "triggers": ["所有模块内文件", "README.md", "__init__.py"],
            "priority": 1,
            "batch_type": "plan_driven"
        }
    },
    # 添加自定义规则...
}
```

#### 层级特定规则
```python
# 存储层特殊处理
"storage_specific": {
    "hot_storage/services/": {
        "triggers": ["cool_storage/services/", "storage_router/"],
        "priority": 3,
        "risk": "high"
    }
}
```

### 分支管理策略

#### 创建功能分支
```bash
# 使用分支管理器创建功能分支
python3 scripts/git_modular_tools/git_branch_manager.py create storage hot cache-optimization

# 输出: feature/storage/hot-cache-optimization
```

#### 分支状态监控
```bash
# 生成分支状态报告
python3 scripts/git_modular_tools/git_branch_manager.py status

# 分析合并影响
python3 scripts/git_modular_tools/git_branch_manager.py analyze feature/storage/hot-cache develop
```

### 质量保证集成

#### 自动质量检查
```bash
# 执行层级质量检查
./scripts/git_modular_tools/plan_driven_git_workflow.sh quality-check storage

# 检查项目：
# - Python语法检查
# - YAML语法验证
# - 方案计划符合性
# - 架构依赖规则
```

#### 提交前验证
```bash
# 验证提交准备就绪
./scripts/git_modular_tools/plan_driven_git_workflow.sh status

# 验证方案计划符合性
./scripts/git_modular_tools/plan_driven_git_workflow.sh validate storage
```

---

## 📊 监控和分析

### 分批效果分析

#### 生成分析报告
```bash
# 分析最近提交的分批效果
python3 scripts/git_modular_tools/batch_commit_analyzer.py --days 30 --output reports

# 报告包含：
# - 分批模式识别
# - 成功率统计
# - 最优批次大小建议
# - 时间间隔分析
```

#### 持续优化指标
- **平均批次大小**: 目标 5-8 个相关文件
- **分批成功率**: 目标 >90%
- **平均处理时间**: 目标 <45分钟/批次
- **跨层影响频率**: 监控并最小化

### 性能监控

#### 关键指标追踪
```bash
# 生成性能报告
python3 scripts/git_modular_tools/git_history_analyzer.py --module L_STORAGE

# 关键指标：
# - 提交频率趋势
# - 文件变更热点
# - 层级协作模式
# - 重构效果评估
```

---

## 🚨 故障处理

### 常见问题解决

#### 1. 方案计划文件缺失
```bash
# 错误信息: "缺少方案计划文件: MODULE_REFACTOR_GUIDE.yaml"
# 解决方案:
cp Claude文档体系/03_开发工具链/模块重构计划通用模板_v1.0.md L_STORAGE/MODULE_REFACTOR_GUIDE.yaml
```

#### 2. 分批冲突
```bash
# 错误信息: "分批执行冲突"
# 解决方案:
git status  # 检查当前状态
git stash   # 暂存冲突变更
# 重新执行分批
```

#### 3. 跨层依赖违规
```bash
# 错误信息: "跨层依赖违规检测"
# 解决方案:
python3 scripts/git_modular_tools/module_dependency_map.py  # 分析依赖关系
# 根据报告调整架构
```

### 紧急回滚程序
```bash
# 1. 立即回滚到最后稳定提交
git log --oneline -10  # 查看最近提交
git reset --hard <stable_commit_hash>

# 2. 创建紧急修复分支
git checkout -b hotfix/emergency-rollback

# 3. 重新评估分批策略
python3 scripts/git_modular_tools/correlation_based_batch_manager.py --analyze
```

---

## 📚 最佳实践

### 日常开发工作流

#### 开发前准备
```bash
# 1. 验证方案计划
./scripts/git_modular_tools/plan_driven_git_workflow.sh validate storage

# 2. 创建功能分支
./scripts/git_modular_tools/plan_driven_git_workflow.sh create-branch storage feature-name

# 3. 检查Git状态
./scripts/git_modular_tools/plan_driven_git_workflow.sh status
```

#### 开发过程中
```bash
# 定期检查变更相关性
python3 scripts/git_modular_tools/correlation_based_batch_manager.py --analyze

# 阶段性质量检查
./scripts/git_modular_tools/plan_driven_git_workflow.sh quality-check storage
```

#### 开发完成后
```bash
# 1. 智能分批提交
python3 scripts/git_modular_tools/correlation_based_batch_manager.py --execute --dry-run
python3 scripts/git_modular_tools/correlation_based_batch_manager.py --execute

# 2. 生成完成报告
python3 scripts/git_modular_tools/batch_commit_analyzer.py --days 1
```

### 团队协作规范

#### 多人协作
- **分支命名**: `plan/<layer>/<feature>-<date>`
- **提交频率**: 每个重要节点立即提交
- **合并策略**: 基于相关性分批合并
- **代码审查**: 高风险批次强制代码审查

#### 质量保证
- **提交前**: 必须通过质量门禁检查
- **分批执行**: 严格按照相关性分批提交
- **风险控制**: 高风险变更分阶段执行
- **回滚预案**: 每个批次都有明确的回滚方案

---

## 📝 更新日志

### v1.0 (2025-09-05)
- ✅ 实现基于相关性的智能分批管理
- ✅ 集成方案计划驱动开发流程
- ✅ 完成五层架构适配和优化
- ✅ 建立完整的工具套件和自动化脚本
- ✅ 创建详细的使用指南和最佳实践

### 计划更新 (v1.1)
- 🔄 基于实际使用反馈优化分批算法
- 🔄 增强Git历史分析和预测能力
- 🔄 完善跨层依赖检测和处理
- 🔄 集成CI/CD自动化支持

---

## 📞 支持和反馈

### 使用问题
如遇使用问题，请按以下步骤处理：
1. 查看本指南的故障处理章节
2. 运行诊断命令获取详细信息
3. 查看生成的报告和日志文件

### 功能改进
欢迎提出改进建议：
- 分批策略优化
- 新的相关性规则
- 自动化程度提升
- 性能优化建议

---

**维护者**: lianghuakaifa_v2开发团队  
**最后更新**: 2025-09-05  
**文档版本**: v1.0
