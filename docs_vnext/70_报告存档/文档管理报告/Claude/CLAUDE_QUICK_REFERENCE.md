> 本文已合并至 vNext：../../docs_vnext/70_报告存档/文档管理报告/Claude/CLAUDE_QUICK_REFERENCE.md

# 🚀 Claude 快速参考手册

**版本**: v1.0  
**用途**: Claude开发工作的一站式参考  
**更新**: 2025-09-01 16:25  

## ⚡ 10秒快速定位

```yaml
🔍 问题解决: 查看 PROBLEM_SOLUTIONS_DB.yaml
📋 常用操作: 查看本文档 "常用操作" 章节  
🚨 避免踩坑: 查看 PITFALLS_PREVENTION.md
📊 项目状态: 查看 CURRENT_STATUS.md
🔗 跨文件问题: 查看 CROSS_FILE_ISSUES.yaml
```

## 📋 项目核心信息

### 🎯 项目基本信息
```yaml
项目名: lianghuakaifa_v2 量化交易系统
技术栈: Python + TypeScript + React
架构: 五层DRY架构
数据库: MySQL + ClickHouse + Redis + MinIO

关键路径:
  UI层: L_UI/
  网关层: L_GATEWAY/
  服务层: L_SERVICE/  
  适配器层: L_ADAPTER/
  存储层: L_STORAGE/
```

### 🔧 核心技术栈版本
```yaml
前端技术栈:
  - TypeScript: ^5.2.0
  - React: ^18.2.0  
  - Vite: ^5.0.0
  - Sass: ^1.69.0

后端技术栈:
  - Python: 3.10+
  - FastAPI: 最新稳定版
  - asyncio: 异步编程

数据库:
  - MySQL: localhost:3306, user: root, password: 860721
  - ClickHouse: 127.0.0.1:9000 (WSL2镜像网络/或端口代理), user: default, password: 860721  
  - Redis: localhost:6379, 无密码
  - MinIO: localhost:9001, access: lianghua_minio, secret: liuyan860721
```

### 🚨 当前已知问题 (P0优先级)
```yaml
1. TypeScript配置不统一: 需要统一UI层TS版本
2. 依赖版本分散: 建议使用pnpm workspace
3. ClickHouse WSL2启动延迟: 需要健康检查重试机制
4. 端口分配无统一管理: 避免端口冲突
```

## ⚡ 常用操作速查

### 🔥 项目启动 (最常用)
```bash
# 前端项目启动
cd L_UI/api_docs
npm install && npm run dev        # API文档 (端口3000)

cd L_UI/web_dashboard  
npm install && npm run dev        # Web仪表板 (端口3001)

# 数据库启动
wsl --exec sudo service clickhouse-server start  # ClickHouse
redis-server &                                   # Redis
# MySQL通常自动运行
```

### 📊 项目状态检查
```bash
# 检查服务状态
mysql -h localhost -u root -p860721 -e "SELECT 1"                    # MySQL
wsl --exec clickhouse-client --query "SELECT 1"                      # ClickHouse  
redis-cli ping                                                       # Redis
curl http://localhost:9001/minio/health/live                        # MinIO

# 检查端口占用
lsof -ti:3000,3001,8000,9000,6379,9001                              # 检查关键端口

# 检查项目结构
tree -L 3 -I 'node_modules|__pycache__|.git|dist'                   # 项目结构
find . -name "*.json" | grep -E "(package|tsconfig)" | head -10     # 配置文件
```

### 🛠️ 开发环境修复
```bash
# NPM问题修复
rm -rf node_modules package-lock.json && npm install                # 彻底重装
npm cache clean --force && npm install                              # 清理缓存

# TypeScript问题修复  
npx tsc --noEmit                                                     # 类型检查
npm install @types/node @types/react --save-dev                     # 更新类型定义

# 数据库连接修复
wsl --exec sudo service clickhouse-server restart                   # 重启ClickHouse
net stop mysql80 && net start mysql80                               # 重启MySQL (Windows)
```

### 📁 文件查找
```bash
# 配置文件查找
find . -name "package.json" -not -path "*/node_modules/*"           # 所有package.json
find . -name "tsconfig*.json"                                       # TS配置文件  
find . -name "*.env*"                                               # 环境配置文件

# 代码文件统计
find . -name "*.py" | wc -l                                         # Python文件数量
find . -name "*.ts" -o -name "*.tsx" | wc -l                       # TypeScript文件数量
find . -name "*.md" | wc -l                                         # Markdown文档数量
```

## 🎯 Claude专用工作流程

### 📋 任务接收标准流程 (2分钟)
```yaml
1. 读取任务要求: 明确具体目标和验收标准
2. 检查当前状态: 查看 CURRENT_STATUS.md 了解项目状态  
3. 查询相关问题: 搜索 PROBLEM_SOLUTIONS_DB.yaml 避免重复踩坑
4. 确认技术栈: 核对本文档中的版本信息
5. 开始执行: 使用标准操作命令
```

### 🔧 开发任务执行流程 (核心)
```yaml
开发前准备:
  - 检查环境: 确认数据库服务正常
  - 更新依赖: npm install (如果package.json有变化)
  - 运行测试: npm run test (如果存在)

开发过程:
  - 遵循现有代码模式和架构
  - 优先查询已有解决方案
  - 及时记录遇到的新问题

开发完成:
  - 功能验证: 手动测试核心功能
  - 代码检查: npx tsc --noEmit && npm run lint  
  - 更新文档: 记录新问题和解决方案
```

### 🐛 问题排查流程 (高效)
```yaml
Step 1: 快速定位 (30秒)
  - 复制错误信息到 PROBLEM_SOLUTIONS_DB.yaml 中搜索
  - 查看是否有直接解决方案

Step 2: 分类处理 (1-2分钟)
  - NPM问题: 删除重装 + 清理缓存
  - 数据库问题: 重启服务 + 检查连接  
  - TypeScript问题: 更新类型定义 + 重启TS服务
  - 环境问题: 重建虚拟环境 + 检查PATH

Step 3: 记录新问题 (1分钟)
  - 如果是新问题，记录到 PROBLEM_SOLUTIONS_DB.yaml
  - 包含: 错误信息、解决方案、验证方法
```

## 📊 项目文件导航

### 🔥 最重要的配置文件 (必须熟悉)
```yaml
核心配置:
  L_UI/api_docs/package.json: API文档系统依赖配置
  L_UI/web_dashboard/tsconfig.json: Web仪表板TS配置
  L_UI/web_dashboard/tsconfig.node.json: Node.js环境TS配置
  MODULE_REFACTOR_GUIDE.md: 模块重构指南 (项目根目录)

数据库配置:
  L_STORAGE/config/: 数据库连接配置
  环境变量文件: .env*, config.yaml等
```

### 📁 重要目录说明
```yaml
L_UI/:
  - api_docs/: API文档系统 (Vite + Swagger UI + ReDoc)
  - web_dashboard/: Web仪表板 (React + TypeScript)
  
L_SERVICE/:
  - 核心业务逻辑
  - 市场数据服务
  - 策略引擎服务
  - 交易执行服务
  
L_STORAGE/:  
  - 四层存储架构
  - 数据库连接和路由
  - 存储优化配置
```

## 🚨 Claude必须避免的操作

### ❌ 绝对不要做
```yaml
文件操作:
  - ❌ 不要直接修改原项目文件内容 (保持无侵入原则)
  - ❌ 不要删除重要的配置文件 (package.json, tsconfig.json等)
  - ❌ 不要忽略TypeScript类型错误强制构建

数据库操作:  
  - ❌ 不要在生产环境执行DROP操作
  - ❌ 不要忽略数据库连接错误继续执行
  - ❌ 不要同时启动多个相同数据库服务实例

开发流程:
  - ❌ 不要跳过环境检查直接开发
  - ❌ 不要重复解决已记录的问题 (先查询PROBLEM_SOLUTIONS_DB)
  - ❌ 不要忽略已知的架构约束和设计原则
```

### ⚠️ 需要谨慎的操作
```yaml
依赖管理:
  - 升级主要依赖版本前先检查兼容性
  - 添加新依赖前确认是否有替代方案
  - 修改package.json前备份原文件

配置修改:
  - 修改数据库配置前确认连接参数
  - 更改端口前检查是否与其他服务冲突  
  - 修改构建配置前在开发环境测试
```

## 🔗 相关文档快速链接

```yaml
问题解决: PROBLEM_SOLUTIONS_DB.yaml
跨文件问题: CROSS_FILE_ISSUES.yaml  
项目状态: CURRENT_STATUS.md
避坑指南: PITFALLS_PREVENTION.md
常用操作: COMMON_OPERATIONS.md
```

## ⚡ 紧急情况处理

### 🚨 系统无法启动
```bash
# 检查关键服务
systemctl status mysql clickhouse-server redis  # Linux
net start mysql80                                # Windows MySQL

# 检查端口占用
lsof -ti:3000,3001,8000,9000 | xargs kill -9    # 强制终止占用进程

# 重建开发环境
rm -rf node_modules package-lock.json
npm install
npm run dev
```

### 🔥 数据库连接失败
```bash
# 快速诊断
ping localhost                                    # 网络连接
telnet localhost 3306                           # MySQL端口
telnet 127.0.0.1 9000                           # ClickHouse端口

# 重启数据库服务  
wsl --exec sudo service clickhouse-server restart
net restart mysql80
redis-server --daemonize yes
```

---

**📝 更新说明**: 本文档专为Claude优化，包含最常用的信息和操作。遇到新问题时及时更新PROBLEM_SOLUTIONS_DB.yaml。

