> 本文已合并至 vNext：../../docs_vnext/00_总览/附录/README_OLD.md

# Scripts 目录说明

**脚本工具集合 - 按功能分类管理**

## 📂 目录结构

```
scripts/
├── setup/              # 环境配置脚本
├── database/           # 数据库管理脚本
├── deployment/         # 部署相关脚本
└── maintenance/        # 运维和管理工具
```

## 🔧 各目录功能说明

### setup/ - 环境配置脚本
**用途**: 系统初始化和开发环境配置

**包含脚本**:
- `setup_dev_environment.py` - 自动化开发环境配置
- `install_dependencies.py` - 依赖安装脚本
- `configure_databases.py` - 数据库配置脚本

**使用场景**:
- 新开发者环境搭建
- CI/CD环境初始化
- Docker镜像构建

### database/ - 数据库管理脚本
**用途**: 数据库初始化、迁移、备份等操作

**包含脚本**:
- `init_databases.py` - 数据库初始化脚本
- `backup_databases.py` - 数据库备份
- `restore_databases.py` - 数据库恢复
- `migrate_schemas.py` - 数据库结构迁移

**使用场景**:
- 新环境数据库部署
- 数据备份恢复
- 数据库版本升级

### deployment/ - 部署相关脚本
**用途**: 生产环境部署和发布管理

**包含脚本**:
- `deploy_production.py` - 生产环境部署
- `deploy_staging.py` - 测试环境部署
- `health_check.py` - 部署后健康检查
- `rollback.py` - 回滚脚本

**使用场景**:
- 生产发布
- 灰度部署
- 紧急回滚

### maintenance/ - 运维和管理工具
**用途**: 日常运维、监控、管理等操作

**包含脚本**:
- `version_manager.py` - 版本管理工具
- `git_flow_manager.py` - Git流程管理
- `log_analyzer.py` - 日志分析工具
- `performance_monitor.py` - 性能监控脚本

**使用场景**:
- 版本发布管理
- 代码分支管理
- 系统监控维护

## 📋 使用规范

### 脚本命名规范
- 动词+名词结构: `action_object.py`
- 使用下划线分隔单词
- 文件名要清晰说明功能

### 脚本开发规范
1. **文件头**: 包含用途、作者、版本信息
2. **参数处理**: 使用argparse处理命令行参数
3. **错误处理**: 完善的异常处理和错误提示
4. **日志记录**: 关键操作要有日志记录
5. **帮助信息**: 提供--help选项

### 执行权限
```bash
# 给脚本添加执行权限
chmod +x scripts/setup/setup_dev_environment.py
```

## 🚀 快速使用

### 环境配置
```bash
# 完整环境配置
python scripts/setup/setup_dev_environment.py --full-setup

# 仅安装依赖
python scripts/setup/setup_dev_environment.py --skip-db-check
```

### 数据库操作
```bash
# 初始化数据库
python scripts/database/init_databases.py

# 数据库健康检查
python scripts/database/check_databases.py
```

### 版本管理
```bash
# 版本升级
python scripts/maintenance/version_manager.py bump --layer STORAGE --type minor

# Git流程管理
python scripts/maintenance/git_flow_manager.py create-feature feature_name
```

---

*脚本目录说明 | 版本: v1.0 | 更新时间: 2025-08-29*
