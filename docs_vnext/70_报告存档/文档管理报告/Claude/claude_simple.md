> 本文已合并至 vNext：../../docs_vnext/70_报告存档/文档管理报告/Claude/claude_simple.md

# Claude工作指南 - lianghuakaifa_v2项目 (精简版)

> **🎯 目标**: 从干净状态开始，专注核心开发任务，避免文档迷宫

## 📋 项目基本信息

**项目定位**: 量化交易系统重构项目  
**架构设计**: 五层架构 (UI → Gateway → Service → Adapter → Storage)  
**开发语言**: Python 3.10+  
**技术栈**: FastAPI + Pydantic v2 + AsyncIO  

## 🏗️ 核心架构

### 五层结构
```
L_UI/          # 用户界面层
L_GATEWAY/     # API网关层  
L_SERVICE/     # 业务服务层
L_ADAPTER/     # 适配器层
L_STORAGE/     # 存储层
```

### 数据库配置
- **Redis**: localhost:6379 (无密码)
- **ClickHouse**: 127.0.0.1:9000 (default/860721, db=lianghua_clickhouse) 
- **MySQL**: localhost:3306 (root/860721, 数据库: lianghua_mysql)
- **MinIO**: localhost:9001 (lianghua_minio/liuyan860721)

## ⚡ 常用命令

### 环境启动
```bash
# 激活环境
cd lianghuakaifa_v2
# Windows: .venv\Scripts\activate

# 开发服务启动
python -m uvicorn main:app --reload --port 8000

# 测试
pytest tests/
```

### 数据库启动
```bash
# 启动所有数据库
scripts\database_startup\start_all_databases.bat

# 健康检查
python scripts/check_databases.py
```

## 🔧 开发规范

### 基本要求
- **类型注解**: 使用Pydantic v2进行类型标注
- **文档**: 所有公共接口需要中文文档  
- **测试**: 新功能必须包含测试用例
- **层级依赖**: 只能向下层依赖，不能跨层调用

### 文件结构规范
- 使用绝对导入路径
- 遵循PEP8代码规范
- 中文注释和文档

## 📁 核心文件位置

### 配置管理
- **统一配置**: `config/configuration_manager.py`
- **数据库配置**: 通过环境变量或配置文件

### 主要模块
- **存储层**: L_STORAGE/ (数据库和存储管理)
- **适配器层**: L_ADAPTER/ (外部接口适配)  
- **服务层**: L_SERVICE/ (核心业务逻辑)
- **网关层**: L_GATEWAY/ (API网关和认证)
- **界面层**: L_UI/ (用户界面)

## 🎯 当前重点任务

1. **环境配置验证**: 确保四层数据库正常运行
2. **基础模块完善**: 逐层完善核心功能模块
3. **接口标准化**: 统一各层级接口规范
4. **测试覆盖**: 提高测试覆盖率

## 📝 开发流程

### 新功能开发
1. 确定功能属于哪一层
2. 查看对应层级的现有模块结构
3. 实现功能并添加测试
4. 更新相关文档

### 问题排查
1. 检查数据库连接状态
2. 查看相关日志文件
3. 运行对应的测试用例
4. 检查配置是否正确

---

**使用说明**: 
- 这是项目的精简指南，专注于日常开发需要
- 复杂的架构文档和历史信息已隔离到backup/目录
- 遇到复杂问题时，可以查阅backup/legacy_docs/中的详细文档

