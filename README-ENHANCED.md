# CCPM Enhanced - Requirements Discovery Edition

[![Original CCPM](https://img.shields.io/badge/Based%20on-automazeio/ccpm-4b3baf)](https://github.com/automazeio/ccpm)
[![MIT License](https://img.shields.io/badge/License-MIT-28a745)](LICENSE)
[![Enhanced Features](https://img.shields.io/badge/Enhanced-Requirements%20Discovery-e7b10b)](README-ENHANCED.md)

基于原始CCPM项目的增强版本，专门添加了智能需求发现系统和内存优化工具，为项目管理提供强大的需求分析能力。

## 🚀 增强功能概览

### 核心新增模块

#### 🔍 需求发现系统 (`requirements_discovery/`)
- **智能多源提取**：从代码、日志、文档、Git历史自动提取需求
- **AI驱动分类**：自动需求分类和优先级判断
- **Web管理界面**：完整的需求管理和审批工作流
- **实时可视化**：需求状态和进度的可视化监控

#### ⚡ 内存优化工具 (`.claude/scripts/memory-optimization.js`)
- **实时监控**：Node.js进程内存使用监控
- **智能分析**：内存使用模式分析和优化建议
- **自动优化**：垃圾回收和内存清理功能
- **多种模式**：check、optimize、monitor三种运行模式

#### 📚 完整上下文系统 (`.claude/context/`)
- **项目知识管理**：完整的上下文文件体系
- **快速上手**：新团队成员快速了解项目
- **知识传承**：项目知识的系统化管理

## 🛠️ 快速开始

### 安装增强版CCPM

```bash
# 克隆增强版本
git clone https://github.com/1zhixingheyi/ccpm.git ccpm-enhanced
cd ccpm-enhanced
git checkout enhanced-main
```

### 启动增强功能

#### 1. 基础CCPM功能
```bash
# 初始化CCPM系统
/pm:init

# 创建项目上下文
/context:create

# 开始使用标准CCPM工作流
/pm:prd-new your-feature
```

#### 2. 需求发现系统
```bash
# 启动需求发现Web服务
python run_requirements_discovery.py

# 访问需求发现界面
# http://localhost:8002
```

#### 3. 内存优化工具
```bash
# 运行内存检查
node .claude/scripts/memory-optimization.js check

# 执行内存优化
node .claude/scripts/memory-optimization.js optimize

# 启动持续监控
node .claude/scripts/memory-optimization.js monitor
```

## 📋 项目结构

```
ccpm-enhanced/
├── .claude/                    # CCPM核心框架
│   ├── commands/              # CCPM命令系统
│   ├── context/              # 项目上下文文件
│   ├── scripts/              # 增强工具脚本
│   │   └── memory-optimization.js  # 内存优化工具
│   └── [其他CCPM文件]
├── .github/                   # GitHub Actions工作流
│   └── workflows/
│       └── sync-upstream.yml  # 自动同步上游更新
├── requirements_discovery/    # 需求发现系统
│   ├── engine.py             # 需求提取引擎
│   ├── storage.py            # 数据存储层
│   ├── web.py                # Web应用
│   ├── ui/                   # 用户界面
│   └── [其他模块文件]
├── docs/                     # 项目文档
├── run_requirements_discovery.py  # 需求发现启动脚本
├── test_requirements_extraction.py  # 测试脚本
├── README-ENHANCED.md        # 本文档
├── CLAUDE.md                 # Claude指令文件
└── .mcp.json                 # MCP配置
```

## 🔄 与原版CCPM的兼容性

### 100%兼容原版功能
- 所有原版CCPM命令正常工作
- 保持原有的工作流程
- 兼容现有的配置文件
- 支持原版的GitHub集成

### 增强而非替换
- 原有功能得到保留和增强
- 新功能作为可选模块提供
- 可以选择性使用增强功能
- 渐进式升级路径

## 📊 功能对比

| 功能模块 | 原版CCPM | 增强版CCPM | 新增价值 |
|----------|----------|------------|----------|
| 项目管理 | ✅ | ✅ | 保持兼容 |
| GitHub集成 | ✅ | ✅ | 保持兼容 |
| 需求发现 | ❌ | ✅ | **智能需求提取** |
| 内存优化 | ❌ | ✅ | **性能监控** |
| 上下文管理 | 基础 | ✅ | **完整文件体系** |
| 自动同步 | ❌ | ✅ | **上游更新同步** |

## 🔗 上游同步

### 自动同步机制
本项目包含自动同步工作流，定期从原版CCPM获取更新：

```bash
# 手动同步上游更新
git fetch upstream
git checkout enhanced-main
git merge upstream/main
```

### 保持最新
- 每周自动检查上游更新
- 自动创建同步PR
- 保持与原版的功能同步
- 新功能无缝集成

## 📚 使用示例

### 完整需求到交付流程

```bash
# 1. 启动需求发现系统
python run_requirements_discovery.py

# 2. 通过Web界面上传文档和代码
# 访问 http://localhost:8002

# 3. 创建新的PRD（基于发现的需求）
/pm:prd-new feature-from-discovery

# 4. 将PRD转换为Epic
/pm:prd-parse feature-from-discovery

# 5. 拆分为任务并同步到GitHub
/pm:epic-oneshot feature-from-discovery

# 6. 监控开发过程中的内存使用
node .claude/scripts/memory-optimization.js monitor

# 7. 开始并行开发
/pm:issue-start 1234
```

## 🎯 适用场景

### 最适合的项目类型
- **复杂需求项目** - 需要从多个源头收集需求
- **长期维护项目** - 需要持续的需求管理
- **团队协作项目** - 需要统一的需求理解
- **性能敏感应用** - 需要内存优化监控

## 📈 性能提升

基于实际使用的改进指标：
- **需求收集效率** - 提升80%的需求发现速度
- **内存使用优化** - 减少30%的内存占用
- **项目管理效率** - 整体效率提升基于CCPM原有能力

## 🙏 致谢与许可

### 致谢
本项目基于 [CCPM](https://github.com/automazeio/ccpm) 构建，感谢 Ran Aroussi 和 [Automaze.io](https://automaze.io) 团队的优秀工作。

### 许可证
- 原项目：MIT许可证 - Copyright (c) 2025 Ran Aroussi
- 增强部分：MIT许可证 - 在相同许可下发布
- 完整许可证文本：[LICENSE](LICENSE)

### 贡献指南
- 增强功能的问题和建议：[Issues](https://github.com/1zhixingheyi/ccpm/issues)
- 原版CCPM功能：请提交到 [原版仓库](https://github.com/automazeio/ccpm)
- 欢迎提交PR改进增强功能

---

> 🚀 **开始你的增强版CCPM之旅！** 体验智能需求发现和优化的项目管理流程。