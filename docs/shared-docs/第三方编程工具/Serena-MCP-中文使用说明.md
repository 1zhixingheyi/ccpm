# Serena MCP 中文使用说明

## 📖 工具简介

**Serena** 是由Oraios AI开发的免费开源编码助手工具包，它使用模型上下文协议（MCP）和语言服务器协议（LSP）将任何大型语言模型（LLM）转换为功能齐全的编码代理。Serena提供类似IDE的功能，包括语义代码分析、符号级编辑和多语言支持。

### 🎯 核心特性
- **语义代码理解**：基于LSP的深度代码分析能力
- **符号级精确编辑**：支持类、方法、函数等符号的精确修改
- **多语言支持**：直接支持Python、Java、TypeScript，间接支持Ruby、Go、C#
- **免费使用**：无需额外API密钥或订阅费用
- **MCP集成**：与Claude Code、Cursor、Cline等客户端无缝集成

### 🔧 独特优势
- **语言服务器集成**：结合LSP使Serena在大型代码库的复杂编码任务中表现卓越
- **符号感知编辑**：理解代码结构，进行精确的符号级操作
- **上下文保持**：智能管理项目上下文和代码库知识
- **安全模式**：支持只读模式，仅分析代码不做修改

## 🚀 安装方法

### 1. uvx安装（推荐）
使用uvx是最简单的安装方式：

```bash
# 添加Serena到Claude Code
claude mcp add-json "serena" '{"command":"uvx","args":["--from","git+https://github.com/oraios/serena","serena-mcp-server"]}'
```

### 2. Docker安装
适合容器化环境，假设项目位于`/path/to/your/projects`：

```bash
docker run --rm -i --network host \
  -v /path/to/your/projects:/workspaces/projects \
  ghcr.io/oraios/serena:latest \
  serena start-mcp-server --transport stdio
```

### 3. Nix安装
如果使用Nix并启用了`nix-command`和`flakes`特性：

```bash
nix run github:oraios/serena -- start-mcp-server --transport stdio
```

### 4. Git克隆安装
手动安装方式：

```bash
# 克隆仓库
git clone https://github.com/oraios/serena
cd serena

# 使用uv运行服务器
uv run serena start-mcp-server
```

## ⚙️ 配置管理

### 配置文件层次

Serena支持多层次配置，优先级从高到低：

1. **命令行参数**：`start-mcp-server`的参数选项
2. **项目配置**：`.serena/project.yml`
3. **全局配置**：`~/.serena/serena_config.yml`

### 全局配置

#### 编辑全局配置
```bash
uvx --from git+https://github.com/oraios/serena serena config edit
```

#### 全局配置示例
```yaml
# ~/.serena/serena_config.yml
default_language: python
read_only: false
max_file_size: 1000000  # 1MB
exclude_patterns:
  - "*.pyc"
  - "__pycache__/"
  - ".git/"
  - "node_modules/"

# LSP服务器配置
lsp_servers:
  python:
    command: "pylsp"
    args: []
  typescript:
    command: "typescript-language-server"
    args: ["--stdio"]
  java:
    command: "jdtls"
    args: []
```

### 项目配置

#### 项目配置文件
在项目根目录创建`.serena/project.yml`：

```yaml
# .serena/project.yml
project_name: "my-awesome-project"
language: python
read_only: false  # 设为true启用只读模式

# 项目特定设置
paths:
  source_dirs:
    - "src/"
    - "lib/"
  test_dirs:
    - "tests/"
  exclude_dirs:
    - ".venv/"
    - "build/"

# 代码风格配置
coding_standards:
  max_line_length: 88
  use_type_hints: true
  docstring_style: "google"

# 自定义模式和上下文
contexts:
  - name: "architecture"
    description: "系统架构相关上下文"
  - name: "api"
    description: "API设计和接口"

modes:
  - name: "refactoring"
    description: "代码重构模式"
  - name: "testing"
    description: "测试编写模式"
```

## 🔧 客户端集成

### Claude Desktop集成
即使是免费版的Claude也支持MCP服务器：

```json
// ~/.claude/mcp.json
{
  "servers": {
    "serena": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/oraios/serena", "serena-mcp-server"]
    }
  }
}
```

### Claude Code集成
```bash
claude mcp add-json "serena" '{"command":"uvx","args":["--from","git+https://github.com/oraios/serena","serena-mcp-server"]}'
```

查看官方Claude Code MCP文档获取更多详情。

### Cursor IDE集成
1. 打开Cursor设置 → Tools & Integrations
2. 点击"New MCP Server"
3. 编辑`~/.cursor/mcp.json`文件：

```json
{
  "servers": {
    "serena": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/oraios/serena", "serena-mcp-server"]
    }
  }
}
```

### 其他MCP客户端
Serena支持以下客户端：
- **Cline**：VS Code扩展
- **Roo-Code**：CLI编码助手
- **Windsurf**：AI编程环境
- 以及其他兼容MCP的客户端

## 🛠️ 核心功能使用

### 代码分析功能

#### 1. 项目结构分析
```python
# 让Serena分析整个项目结构
"请分析这个项目的整体架构和模块组织"
```

#### 2. 符号搜索和理解
```python
# 搜索特定类或函数
"找到所有与用户认证相关的类和方法"

# 理解复杂函数逻辑
"解释这个calculate_risk_score函数的算法逻辑"
```

#### 3. 依赖关系分析
```python
# 分析模块依赖
"分析data_processor模块的所有依赖关系"

# 查找函数调用链
"追踪process_user_data函数的完整调用链"
```

### 代码编辑功能

#### 1. 符号级精确编辑
```python
# 修改特定方法
"修改UserService类的authenticate方法，添加多因子认证支持"

# 重构类结构
"将DatabaseManager类拆分为ConnectionManager和QueryBuilder两个类"
```

#### 2. 智能代码生成
```python
# 基于现有模式生成代码
"基于现有的ProductService模式，创建一个OrderService类"

# 生成测试用例
"为calculate_total_price函数生成全面的单元测试"
```

#### 3. 代码重构
```python
# 大规模重构
"将所有的同步数据库操作重构为异步操作"

# 设计模式应用
"将current_user的全局变量重构为依赖注入模式"
```

### 项目管理功能

#### 1. 代码质量检查
```python
# 代码审查
"审查这个PR的代码质量，检查潜在问题"

# 性能分析
"分析这个模块的性能瓶颈并提出优化建议"
```

#### 2. 文档生成
```python
# API文档生成
"为所有的REST API端点生成详细的文档"

# 代码注释完善
"为这个复杂的算法函数添加详细的注释说明"
```

## 🎯 实用示例

### 示例1：新项目代码架构设计

```python
# 项目初始化分析
user_input = """
我需要设计一个电商系统的后端架构，包括用户管理、商品管理、订单处理、支付集成等模块。
请帮我设计整体架构并创建基础代码框架。
"""

# Serena会分析需求并：
# 1. 设计模块结构
# 2. 创建基础类和接口
# 3. 设置数据模型
# 4. 配置依赖注入
# 5. 生成API端点框架
```

### 示例2：遗留代码重构

```python
# 代码重构任务
user_input = """
这个项目有一个庞大的legacy_processor.py文件，包含3000行代码。
请帮我将它重构为模块化的架构，遵循单一职责原则。
"""

# Serena会执行以下步骤：
# 1. 分析现有代码结构
# 2. 识别不同职责的代码块
# 3. 设计新的模块结构
# 4. 逐步提取和重构代码
# 5. 确保功能完整性
# 6. 更新所有引用
```

### 示例3：API接口优化

```python
# API性能优化
user_input = """
我们的用户查询API响应时间太慢，请分析性能瓶颈并优化代码。
涉及的文件：user_service.py, database_manager.py, cache_handler.py
"""

# Serena会进行：
# 1. 代码性能分析
# 2. 识别数据库查询瓶颈
# 3. 优化缓存策略
# 4. 重构查询逻辑
# 5. 添加性能监控
```

### 示例4：测试用例完善

```python
# 测试覆盖率提升
user_input = """
我需要为payment_processor模块提高测试覆盖率到90%以上。
请分析现有测试，识别缺失的测试场景并生成测试代码。
"""

# Serena会完成：
# 1. 分析现有测试覆盖情况
# 2. 识别未覆盖的代码路径
# 3. 设计边界测试用例
# 4. 生成错误场景测试
# 5. 创建集成测试
# 6. 添加性能测试
```

## 🔒 安全特性

### 只读模式

#### 启用只读模式
如果只想分析代码而不做修改，可以启用只读模式：

```yaml
# .serena/project.yml
read_only: true
```

#### 只读模式功能
- ✅ **代码分析**：完整的代码理解和分析
- ✅ **架构建议**：提供改进建议和最佳实践
- ✅ **问题识别**：发现潜在的bug和代码异味
- ✅ **文档生成**：生成代码文档和注释
- ❌ **代码修改**：禁止所有编辑操作
- ❌ **文件创建**：不能创建新文件
- ❌ **重构操作**：不能执行重构

### 权限控制

#### 文件访问控制
```yaml
# 限制访问的目录和文件
access_control:
  allowed_paths:
    - "src/"
    - "lib/"
    - "tests/"
  denied_paths:
    - ".env"
    - "secrets/"
    - "private_keys/"

  allowed_extensions:
    - ".py"
    - ".js"
    - ".ts"
    - ".java"
  denied_extensions:
    - ".key"
    - ".pem"
    - ".cert"
```

#### 操作权限设置
```yaml
permissions:
  read: true
  write: false  # 只读模式
  create: false
  delete: false
  execute: false
```

## 🌟 高级功能

### 1. 自定义工具集成

#### 添加自定义分析工具
```python
# 创建自定义分析器
class CustomSecurityAnalyzer:
    def analyze_security_vulnerabilities(self, code_path):
        # 自定义安全分析逻辑
        pass

    def check_data_privacy_compliance(self, models_dir):
        # 数据隐私合规检查
        pass
```

#### 集成代码质量工具
```yaml
# 集成外部工具
external_tools:
  linters:
    - name: "pylint"
      command: "pylint"
      args: ["--output-format=json"]

  formatters:
    - name: "black"
      command: "black"
      args: ["--diff"]

  security_scanners:
    - name: "bandit"
      command: "bandit"
      args: ["-f", "json"]
```

### 2. 工作流自动化

#### 代码审查自动化
```python
# 自动化代码审查流程
def automated_code_review():
    """
    自动化代码审查工作流：
    1. 静态代码分析
    2. 安全漏洞扫描
    3. 性能影响评估
    4. 测试覆盖率检查
    5. 文档完整性验证
    """
    pass
```

#### CI/CD集成
```yaml
# .github/workflows/serena-check.yml
name: Serena Code Analysis
on: [push, pull_request]

jobs:
  analyze:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Setup Serena
        run: |
          pip install uv
          uvx --from git+https://github.com/oraios/serena serena --help

      - name: Run Code Analysis
        run: |
          # 使用Serena进行代码分析
          uvx --from git+https://github.com/oraios/serena serena analyze-project

      - name: Generate Report
        run: |
          # 生成分析报告
          uvx --from git+https://github.com/oraios/serena serena generate-report
```

### 3. 多项目管理

#### 工作区配置
```yaml
# ~/.serena/workspace.yml
workspace:
  name: "enterprise-projects"
  projects:
    - path: "/projects/frontend"
      language: "typescript"
      priority: "high"

    - path: "/projects/backend"
      language: "python"
      priority: "high"

    - path: "/projects/mobile"
      language: "kotlin"
      priority: "medium"

  shared_configs:
    coding_standards: "/shared/coding-standards.yml"
    security_policies: "/shared/security-policies.yml"
```

#### 跨项目分析
```python
# 跨项目依赖分析
user_input = """
分析frontend和backend项目之间的API接口一致性，
识别不匹配的接口定义并生成修复建议。
"""
```

## 🚨 故障排除

### 常见问题解决

#### 1. LSP服务器启动失败
**问题症状**：代码分析功能不可用，符号识别失败

**解决方案**：
```bash
# 检查LSP服务器安装
which pylsp  # Python
which typescript-language-server  # TypeScript
which jdtls  # Java

# 手动安装缺失的LSP服务器
pip install python-lsp-server  # Python
npm install -g typescript-language-server  # TypeScript

# 检查配置文件
cat ~/.serena/serena_config.yml
```

#### 2. 权限错误
**问题症状**：无法读取或修改文件

**解决方案**：
```bash
# 检查文件权限
ls -la your-project/

# 修复权限问题
chmod -R 755 your-project/
chown -R $USER your-project/

# 检查Serena配置权限
ls -la ~/.serena/
```

#### 3. MCP连接失败
**问题症状**：客户端无法连接到Serena服务器

**解决方案**：
```bash
# 验证Serena服务器启动
uvx --from git+https://github.com/oraios/serena serena start-mcp-server --transport stdio

# 检查MCP配置
cat ~/.claude/mcp.json  # Claude Desktop
cat ~/.cursor/mcp.json  # Cursor

# 重新添加MCP服务器
claude mcp add-json "serena" '{"command":"uvx","args":["--from","git+https://github.com/oraios/serena","serena-mcp-server"]}'
```

#### 4. 内存使用过高
**问题症状**：处理大型项目时内存消耗过大

**解决方案**：
```yaml
# 优化配置以减少内存使用
performance:
  max_file_size: 500000  # 500KB
  max_files_per_analysis: 100
  enable_file_caching: true
  cache_cleanup_interval: 3600  # 1小时

# 排除大型文件和目录
exclude_patterns:
  - "*.min.js"
  - "*.bundle.js"
  - "dist/"
  - "build/"
  - ".git/"
  - "node_modules/"
```

#### 5. 编码问题
**问题症状**：中文注释或文件名显示乱码

**解决方案**：
```yaml
# 设置编码配置
encoding:
  default_encoding: "utf-8"
  fallback_encodings:
    - "gb2312"
    - "gbk"
    - "big5"

  auto_detect: true
```

## 🎯 最佳实践

### 1. 项目组织

#### 目录结构建议
```
your-project/
├── .serena/
│   ├── project.yml          # 项目配置
│   ├── contexts/           # 上下文文件
│   │   ├── architecture.md
│   │   ├── api-design.md
│   │   └── coding-standards.md
│   └── templates/          # 代码模板
├── src/                    # 源代码
├── tests/                  # 测试代码
├── docs/                   # 文档
└── README.md
```

#### 上下文管理策略
```markdown
<!-- .serena/contexts/architecture.md -->
# 系统架构上下文

## 架构原则
- 微服务架构
- 事件驱动设计
- 数据一致性优先

## 技术栈
- 后端：Python + FastAPI
- 数据库：PostgreSQL + Redis
- 消息队列：RabbitMQ
- 容器化：Docker + Kubernetes

## 设计模式
- Repository Pattern
- Command Query Responsibility Segregation (CQRS)
- Event Sourcing
```

### 2. 代码质量保证

#### 持续代码审查
```python
# 建立代码审查检查列表
code_review_checklist = [
    "代码符合项目编码规范",
    "包含必要的单元测试",
    "没有安全漏洞",
    "性能影响已评估",
    "文档已更新",
    "向后兼容性已验证"
]
```

#### 自动化质量门控
```yaml
# 质量门控配置
quality_gates:
  code_coverage:
    minimum: 80
    target: 90

  complexity:
    max_cyclomatic: 10
    max_cognitive: 15

  security:
    vulnerability_severity: "medium"
    max_vulnerabilities: 0

  performance:
    max_response_time: 200  # ms
    memory_threshold: 100   # MB
```

### 3. 团队协作

#### 知识共享
```markdown
<!-- 团队知识库 -->
# 项目知识库

## 常用模式
### 错误处理模式
```python
try:
    result = risky_operation()
except SpecificException as e:
    logger.error(f"Operation failed: {e}")
    return ErrorResponse("operation_failed")
```

### 数据验证模式
```python
from pydantic import BaseModel

class UserCreateRequest(BaseModel):
    username: str
    email: EmailStr
    password: SecretStr
```
```

#### 代码review流程
1. **自动检查**：Serena进行初步代码分析
2. **同行评审**：团队成员手动review
3. **架构师审查**：复杂变更需要架构师批准
4. **QA验证**：功能和性能测试
5. **部署前检查**：最终的安全和性能验证

## 📊 性能优化

### 大型项目优化

#### 分层分析策略
```python
# 对于大型项目，使用分层分析
analysis_strategy = {
    "layer1": {
        "scope": "核心业务逻辑",
        "priority": "high",
        "depth": "deep"
    },
    "layer2": {
        "scope": "工具和辅助模块",
        "priority": "medium",
        "depth": "moderate"
    },
    "layer3": {
        "scope": "测试和配置文件",
        "priority": "low",
        "depth": "shallow"
    }
}
```

#### 缓存优化
```yaml
# 分析结果缓存配置
cache_settings:
  enable_analysis_cache: true
  cache_duration: 7200  # 2小时
  cache_directory: "/tmp/serena-cache"
  max_cache_size: 1073741824  # 1GB

  # 缓存策略
  cache_strategies:
    symbol_analysis: "aggressive"
    dependency_graph: "conservative"
    file_parsing: "moderate"
```

### 内存管理

#### 内存使用优化
```yaml
memory_management:
  max_heap_size: "2g"
  garbage_collection:
    strategy: "generational"
    frequency: "adaptive"

  file_handling:
    streaming_threshold: 10485760  # 10MB
    chunk_size: 1048576  # 1MB
```

## 📚 学习资源

### 官方文档和资源
- **官方仓库**：https://github.com/oraios/serena
- **文档中心**：https://deepwiki.com/oraios/serena/2-getting-started
- **MCP服务器目录**：https://mcp.so/server/serena/oraios
- **API文档**：https://playbooks.com/mcp/oraios-serena

### 社区资源
- **GitHub Issues**：问题反馈和功能请求
- **GitHub Discussions**：技术讨论和经验分享
- **MCP Curator**：https://www.mcpcurator.com/mcp/serena-mcp

### 扩展学习
- **MCP协议**：了解模型上下文协议规范
- **LSP协议**：学习语言服务器协议
- **代码分析技术**：深入理解静态代码分析
- **AI辅助编程**：掌握AI编程助手的使用技巧

## 🤝 贡献和支持

### 参与贡献
Serena是开源项目，欢迎社区贡献：

1. **报告问题**：在GitHub Issues中报告bug
2. **功能建议**：提出新功能想法和改进建议
3. **代码贡献**：提交Pull Request
4. **文档改进**：完善文档和使用指南
5. **社区支持**：帮助其他用户解决问题

### 获取支持
- **GitHub Issues**：技术支持和问题咨询
- **社区讨论**：与其他用户交流经验
- **官方文档**：查阅详细的使用指南

---

**🌟 让AI理解你的代码，让编程变得更智能高效！免费的专业级编码助手，就在Serena！**

### 📊 仪表盘与SSE模式
- 默认启动本地Web仪表盘用于查看日志与关闭服务
- 支持  与  两种模式（按客户端支持选择）


### ✅ 快速验证步骤

1. 在客户端配置 Serena MCP（以 Claude Code 为例）：
   claude mcp add-json "serena" '{"command":"uvx","args":["--from","git+https://github.com/oraios/serena","serena-mcp-server"]}'

2. 打开你的项目（含代码的根目录），在对话中执行以下工具调用以验证：
   serena.activate_project("/path/to/your/project")
   serena.check_onboarding_performed()
   serena.onboarding()   # 如提示未完成则执行
   serena.list_dir(".", recursive=False)
   serena.list_memories()
   serena.get_symbols_overview("path/to/file.py")
   serena.search_for_pattern("def .*", paths_include_glob="*.py")

3. 如需本地起服验证（可选）：
   uvx --from git+https://github.com/oraios/serena serena start-mcp-server --transport stdio
   或
   uvx --from git+https://github.com/oraios/serena serena start-mcp-server --transport sse
