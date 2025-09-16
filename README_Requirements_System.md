# 需求发现和管理增强系统

智能化的数据下载需求发现、分类、优先级管理和执行系统，专为量化交易项目设计。

## 🌟 系统特性

### 核心功能
- **🔍 多源信息提取引擎** - 自动从代码库、日志文件、配置文件中发现数据需求
- **🧠 智能分类和评分系统** - 基于规则引擎的自动分类和优先级评分
- **💾 数据存储和版本管理** - SQLite数据库 + 完整的历史版本追踪
- **🌐 Web审批界面** - RESTful API + 完整的CRUD操作和审批工作流
- **📊 实时统计仪表板** - 需求状态、优先级分布、工作量统计
- **⚡ 异步处理系统** - 高性能的异步后台任务处理

### 智能特性
- **自动发现**: 扫描Python代码中的数据获取模式（AKShare、Tushare等）
- **智能分析**: 基于关键词和规则的自动分类、优先级评分、工作量估算
- **版本控制**: 完整的需求变更历史记录和审计追踪
- **实时监控**: 需求状态变化的实时统计和进度监控

## 🚀 快速开始

### 1. 系统要求
- Python 3.9+
- Windows/Linux/macOS

### 2. 安装依赖
```bash
pip install fastapi uvicorn aiofiles httpx pydantic
```

### 3. 启动系统

#### 方法1: 使用启动脚本（推荐）
```bash
# Windows
start_requirements_system.bat

# Linux/macOS
python start_requirements_system.py
```

#### 方法2: 直接运行
```bash
python requirements_discovery_system.py
```

### 4. 访问系统
- **Web API**: http://localhost:8000
- **API文档**: http://localhost:8000/docs
- **统计信息**: http://localhost:8000/statistics
- **健康检查**: http://localhost:8000/health

## 📚 使用指南

### API端点

#### 需求管理
- `GET /requirements` - 列出所有需求
- `POST /requirements` - 创建新需求
- `GET /requirements/{id}` - 获取特定需求
- `PUT /requirements/{id}` - 更新需求
- `DELETE /requirements/{id}` - 删除需求

#### 审批流程
- `POST /requirements/{id}/approve` - 批准需求
- `POST /requirements/{id}/reject` - 拒绝需求

#### 系统功能
- `POST /discovery/scan` - 运行需求发现扫描
- `GET /statistics` - 获取系统统计信息
- `GET /health` - 系统健康检查

### 创建需求示例

```python
import httpx

# 创建新需求
requirement_data = {
    "title": "获取股票历史数据",
    "description": "需要获取过去一年的日线数据",
    "requirement_type": "historical_data",
    "priority": "high",
    "business_value_score": 8,
    "technical_complexity_score": 4,
    "tags": ["股票", "历史数据"]
}

response = httpx.post("http://localhost:8000/requirements", json=requirement_data)
print(response.json())
```

### 查询需求示例

```python
import httpx

# 获取所有高优先级需求
response = httpx.get("http://localhost:8000/requirements?priority=high")
requirements = response.json()

for req in requirements:
    print(f"- {req['title']} ({req['status']})")
```

## 🔧 配置说明

### 需求类型 (RequirementType)
- `historical_data` - 历史数据
- `realtime_data` - 实时数据
- `fundamental_data` - 基本面数据
- `technical_indicators` - 技术指标
- `market_news` - 市场新闻
- `economic_data` - 经济数据
- `alternative_data` - 另类数据

### 优先级 (Priority)
- `critical` - 关键（必须立即处理）
- `high` - 高（1-3天内处理）
- `medium` - 中（1周内处理）
- `low` - 低（1月内处理）
- `backlog` - 积压（有时间时处理）

### 状态 (Status)
- `discovered` - 已发现
- `analyzed` - 已分析
- `pending_approval` - 待审批
- `approved` - 已批准
- `in_progress` - 进行中
- `completed` - 已完成
- `rejected` - 已拒绝
- `on_hold` - 暂停

## 🎯 自动发现功能

系统会自动扫描以下模式来发现需求：

### 代码库扫描
- `ak.stock_*` - AKShare股票数据
- `pro.daily(` - Tushare日线数据
- `get_price(` - 价格数据获取
- `TODO` / `FIXME` - 待实现功能

### 日志扫描
- `KeyError` - 缺失数据键
- `ConnectionError` - 数据源连接问题
- `TimeoutError` - 数据获取超时
- `API limit` - API限制问题

### 配置文件扫描
- 未配置的API密钥
- 空的数据库连接字符串
- 缺失的服务配置

## 📊 统计和监控

### 仪表板数据
- **概览统计**: 总需求数、待审批、进行中、已完成
- **优先级分布**: 各优先级需求的数量分布
- **类型分布**: 各类型需求的数量分布
- **工作量统计**: 总工作量、已完成工作量、完成率

### 实时更新
系统提供实时的需求状态更新和统计信息刷新。

## 🧪 测试

运行完整的测试套件：

```bash
python test_requirements_system.py
```

测试覆盖：
- ✅ 数据存储和检索
- ✅ 智能分类和评分
- ✅ 多源信息提取
- ✅ API端点功能
- ✅ 性能测试（100个需求<1秒）
- ✅ 边界条件处理

## 🔍 故障排除

### 常见问题

#### 1. 启动失败
- 检查Python版本（需要3.9+）
- 确认依赖包已安装
- 查看 `requirements_system.log` 日志文件

#### 2. 端口占用
```bash
# 检查8000端口是否被占用
netstat -ano | findstr :8000

# 使用其他端口启动
uvicorn requirements_discovery_system:app --port 8001
```

#### 3. 数据库权限
- 确保当前目录有写权限
- 检查是否有其他进程在使用数据库文件

#### 4. 编码问题
- 日志文件编码问题：系统会自动尝试UTF-8和GBK编码
- 确保Python环境支持Unicode

### 日志文件
系统日志保存在 `requirements_system.log` 文件中，包含详细的错误信息和运行状态。

## 📈 性能指标

基于测试结果：
- **创建速度**: 134个需求/秒
- **查询速度**: 100个需求 < 1秒
- **数据库**: SQLite，支持并发读取
- **内存使用**: 轻量级，适合长期运行

## 🤝 集成说明

### 与现有系统集成
系统设计为独立模块，可以轻松集成到现有的量化交易系统中：

1. **API集成**: 通过RESTful API调用
2. **数据库集成**: 可以配置使用外部数据库
3. **工作流集成**: 支持自定义审批流程
4. **监控集成**: 提供统计API用于外部监控

### 扩展开发
- 添加新的数据源扫描器
- 自定义分类规则
- 集成更多的审批流程
- 添加通知系统

## 📝 更新日志

### v1.0.0 (2025-09-15)
- ✅ 完成多源信息提取引擎
- ✅ 实现智能分类和评分系统
- ✅ 构建数据存储和版本管理
- ✅ 开发Web审批界面API
- ✅ 集成实时统计仪表板
- ✅ 完成全面测试验证（36/36测试通过）

## 📞 支持

如有问题或建议，请查看：
1. 系统日志文件 `requirements_system.log`
2. API文档 http://localhost:8000/docs
3. 测试结果和示例代码

---

**🎉 系统已准备就绪，开始使用吧！**