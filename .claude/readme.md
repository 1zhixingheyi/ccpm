# 量化交易系统 v2 - CCPM 项目管理框架

## 🚀 项目架构与演进状态

### 系统概览
本项目是一个成熟的量化交易系统（v2版本），集成了完整的需求发现和项目管理生态：

```
量化交易系统 v2
├── 需求发现系统 (requirements_discovery/) - 智能需求提取与管理
├── CCPM 框架 (.claude/) - Claude Code 项目管理
├── Web 仪表板 - 数据可视化与监控
└── 内存优化工具 - Node.js 性能优化
```

### 核心功能模块

#### 🔍 需求发现系统
- **多源提取**：代码、日志、文档、Git历史自动提取需求
- **智能分类**：AI驱动的需求分类和优先级判断
- **Web界面**：localhost:8001 可视化需求管理
- **审批流程**：需求审核和状态跟踪

#### 📋 项目管理（CCPM）
- **PRD → Epic → Task**：完整的工作流管理
- **并行开发**：多分支任务协调
- **GitHub集成**：自动化PR和问题跟踪
- **代理协调**：多Agent并行执行

#### 📊 可视化监控
- **ASCII艺术**：终端友好的进度显示
- **Web仪表板**：实时项目状态监控
- **规范文档监控**：文档合规性检查
- **性能指标**：内存使用和优化建议

#### ⚡ 内存优化
- **自动检测**：Node.js进程内存使用监控
- **智能优化**：基于使用模式的优化建议
- **测试工具**：内存压力测试和基准测试

### 项目成熟度指标
- ✅ **99个配置文件** - 完整的项目配置体系
- ✅ **完整上下文** - 9个context文件提供全方位项目信息
- ✅ **生产级工具** - 内存优化、测试框架、部署脚本
- ✅ **实现验证** - 功能性需求发现系统已实现并可运行

## 📁 目录结构

### 核心配置
```
.claude/
├── readme.md              # 本文档
├── CLAUDE.md              # Claude 行为指令
├── .mcp.json              # MCP 服务配置
└── project.json           # 项目元数据
```

### 项目管理
```
prds/                      # 产品需求文档
├── requirements.md        # 需求发现系统PRD
└── [其他PRD文档]

epics/                     # 史诗级任务
├── requirements/          # 需求发现史诗
│   ├── epic.md           # 史诗描述
│   └── tasks/            # 8个具体任务
└── [其他史诗]
```

### 上下文信息
```
context/                   # 项目上下文
├── README.md             # 上下文系统说明
├── project-overview.md   # 项目概览
├── tech-context.md       # 技术上下文
├── progress.md           # 进度跟踪
└── [6个其他上下文文件]
```

### 工具与脚本
```
scripts/                   # 自动化脚本
├── memory-optimization.js # Node.js内存优化
├── memory-test.js        # 内存测试工具
└── [其他工具脚本]

commands/                  # 自定义命令
agents/                    # 代理配置
rules/                     # 项目规则
```

## 🛠️ 快速开始

### 启动需求发现系统
```bash
# 启动主服务（端口8000）
python main.py

# 启动需求发现服务（端口8001）
python run_requirements_discovery.py
```

### 访问Web界面
- **主仪表板**: http://localhost:8000
- **需求发现**: http://localhost:8001
- **API文档**: http://localhost:8000/docs

### 使用CCPM命令
```bash
# 初始化上下文
/context:create

# 加载项目上下文
/context:prime

# 更新项目进度
/context:update

# 创建新Epic
/epic:create

# 并行执行任务
/parallel
```

## 🔄 系统复用指南

### 复用到新项目

#### 方案1：完整系统复用
```bash
# 复制整个.claude目录
cp -r .claude/ /path/to/new/project/

# 复制需求发现系统
cp -r requirements_discovery/ /path/to/new/project/

# 更新配置文件中的项目特定信息
```

#### 方案2：仅CCPM框架
```bash
# 复制CCPM核心文件
cp .claude/{CLAUDE.md,.mcp.json,project.json} /path/to/new/project/.claude/
cp -r .claude/{commands,agents,rules,context} /path/to/new/project/.claude/
```

#### 方案3：仅需求发现
```bash
# 复制需求发现系统
cp -r requirements_discovery/ /path/to/new/project/
cp {main.py,run_requirements_discovery.py} /path/to/new/project/
```

### 配置更新检查清单
- [ ] 更新 `.claude/project.json` 中的项目名称和描述
- [ ] 修改 `.claude/context/` 中的项目特定信息
- [ ] 更新 `requirements_discovery/` 中的项目路径配置
- [ ] 检查端口配置是否冲突
- [ ] 验证MCP服务配置

## 📊 与v3版本对比

### v2版本优势（当前项目）
- **内容丰富度**：99个文件 vs 85个文件
- **实现完整性**：包含可运行的需求发现系统
- **工具成熟度**：内存优化、测试工具等生产级工具
- **上下文完整**：9个详细的context文件

### v3版本特性
- **现代化框架**：更新的output-styles系统
- **标准化结构**：改进的文档组织方式
- **简化配置**：减少冗余配置文件

## 🔗 相关资源

- **主服务API**: http://localhost:8000/docs
- **需求发现界面**: http://localhost:8001
- **项目仓库**: 当前Git仓库
- **技术文档**: `.claude/context/tech-context.md`
- **进度跟踪**: `.claude/context/progress.md`

## 🎯 下一步行动

1. **日常开发**：使用 `/context:prime` 加载项目上下文
2. **需求管理**：通过Web界面管理和审批需求
3. **性能监控**：运行内存优化工具检查系统性能
4. **进度更新**：定期使用 `/context:update` 更新项目状态

---

> 这是一个成熟的量化交易项目管理生态系统，集成了智能需求发现、自动化项目管理和性能优化工具。通过Web界面和命令行工具，支持完整的项目开发生命周期。