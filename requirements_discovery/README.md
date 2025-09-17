# Requirements Discovery - 智能需求发现和管理系统

完整的需求发现和管理系统，支持从代码、文档和其他文件中智能提取需求信息。

## ✨ 主要特性

- 🔍 **智能需求提取** - 支持从多种文件格式中提取需求信息
- 💾 **双重存储** - SQLite数据库 + JSON文件备份
- 🌐 **Web界面** - 现代化的Web管理界面
- 🚀 **异步支持** - 高性能异步处理
- 📊 **统计分析** - 详细的需求统计和分析
- 🔧 **API接口** - 完整的RESTful API
- 🎨 **UI组件** - 内置的前端组件
- 📝 **文档齐全** - 完整的使用文档和示例

## 🚀 快速开始

### 安装

```bash
# 从源码安装
git clone <repository-url>
cd requirements_discovery
pip install -e .

# 或者直接安装
pip install requirements-discovery
```

### 基本使用

```python
from requirements_discovery import create_engine, create_storage, create_web_app

# 创建引擎和存储
engine = create_engine({
    "concurrent_limit": 5,
    "enable_nlp": True,
    "min_confidence": 0.6
})

storage = create_storage("sqlite:///requirements.db")
await storage.initialize()

# 提取需求
result = await engine.extract_from_directory("./project", ["*.py", "*.md"])
print(f"发现 {len(result.requirements)} 个需求")

# 存储需求
for req in result.requirements:
    await storage.store_requirement(req.__dict__)
```

### Web服务

```python
from requirements_discovery import create_web_app
import uvicorn

# 创建Web应用
engine = create_engine()
storage = create_storage()
app = create_web_app(engine, storage)

# 运行服务
uvicorn.run(app.get_app(), host="0.0.0.0", port=8000)
```

或使用命令行：

```bash
# 启动Web服务
requirements-discovery --host 0.0.0.0 --port 8000

# 或简写
reqd --port 8000
```

## 📁 模块结构

```
requirements_discovery/
├── __init__.py              # 模块入口
├── engine.py               # 需求提取引擎
├── storage.py              # 存储管理器
├── web.py                  # Web应用
├── main.py                 # 主程序入口
├── setup.py                # 安装配置
├── README.md               # 说明文档
├── examples/               # 使用示例
│   ├── requirements_engine_demo.py
│   └── basic_usage.py
├── tests/                  # 测试文件
│   ├── test_complete_module.py
│   └── test_requirements_engine.py
├── scripts/                # 工具脚本
│   ├── start_system.py
│   └── analyze_api_requirements.py
├── ui/                     # 前端UI
│   ├── css/
│   ├── js/
│   └── images/
├── templates/              # HTML模板
├── docs/                   # 详细文档
└── requirements.txt        # 依赖列表
```

## 🔧 高级配置

### 引擎配置

```python
engine_config = {
    "concurrent_limit": 10,        # 并发限制
    "enable_nlp": True,            # 启用NLP处理
    "min_confidence": 0.7,         # 最小置信度
    "patterns": {                  # 自定义模式
        "custom": r"(?i)custom\s*:?\s*(.+?)(?:\n|$)"
    }
}
```

### 存储配置

```python
storage_config = {
    "database_url": "sqlite:///my_requirements.db",
    "json_base_path": "./backup",
    "enable_backup": True,
    "backup_interval": 3600        # 备份间隔(秒)
}
```

### Web配置

```python
web_config = {
    "title": "我的需求管理系统",
    "description": "智能化需求发现和管理",
    "version": "1.0.0",
    "enable_auth": False,          # 启用认证
    "cors_origins": ["*"]          # CORS设置
}
```

## 📊 API接口

### 需求提取
- `POST /api/extract` - 提取需求
- `GET /api/extract/status/{task_id}` - 查询提取状态

### 需求管理
- `GET /api/requirements` - 获取需求列表
- `POST /api/requirements` - 创建需求
- `PUT /api/requirements/{id}` - 更新需求
- `DELETE /api/requirements/{id}` - 删除需求

### 搜索和统计
- `GET /api/search?q={query}` - 搜索需求
- `GET /api/stats` - 获取统计信息
- `GET /api/health` - 健康检查

详细API文档请访问 `/docs` 端点。

## 🎨 前端界面

系统提供完整的Web界面，包括：

- 📝 需求提取页面
- 📋 需求管理界面
- 🔍 搜索和过滤功能
- 📊 统计和报表
- ⚙️ 配置管理

访问 `http://localhost:8000` 查看界面。

## 🧪 测试

```bash
# 运行所有测试
python -m pytest tests/ -v

# 运行特定测试
python tests/test_complete_module.py

# 覆盖率测试
pip install coverage
coverage run -m pytest tests/
coverage report -m
```

## 📖 示例

查看 `examples/` 目录中的示例代码：

- `requirements_engine_demo.py` - 基本使用演示
- `basic_usage.py` - 快速开始示例
- `advanced_config.py` - 高级配置示例

## 🛠️ 开发

### 开发环境设置

```bash
git clone <repository-url>
cd requirements_discovery
pip install -e ".[dev]"
```

### 代码规范

```bash
# 格式化代码
black .
isort .

# 检查代码
flake8 .

# 运行测试
pytest tests/ -v
```

## 📄 许可证

MIT License

## 🤝 贡献

欢迎提交Issue和Pull Request！

## 📞 支持

- 📧 邮件: dev@lianghuakaifa.com
- 🐛 问题反馈: GitHub Issues
- 📖 文档: [在线文档](https://requirements-discovery.readthedocs.io/)

---

© 2024 lianghuakaifa_v2开发团队