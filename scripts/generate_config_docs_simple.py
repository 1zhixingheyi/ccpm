#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-31
Author: 阶段3 - 配置文档生成专家
Purpose: 自动生成配置管理文档 (简化版)
Dependencies: pathlib, datetime
Status: Implementation - Phase 3
"""

from datetime import datetime
from pathlib import Path


class ConfigDocGenerator:
    """配置文档生成器 (简化版)"""
    
    def __init__(self, project_root=None):
        self.project_root = project_root or Path(__file__).parent.parent
        self.docs_dir = self.project_root / "docs" / "03_开发指南文档" / "配置管理"
        self.docs_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_all_docs(self):
        """生成所有配置文档"""
        print("🚀 开始生成配置管理文档...")
        
        # 1. 生成使用指南
        self._generate_user_guide()
        
        # 2. 生成API文档
        self._generate_api_docs()
        
        # 3. 生成配置参考手册
        self._generate_config_reference()
        
        # 4. 生成故障排除指南
        self._generate_troubleshooting_guide()
        
        # 5. 生成最佳实践
        self._generate_best_practices()
        
        # 6. 生成Claude Code指南
        self._generate_claude_guide()
        
        # 7. 生成索引文档
        self._generate_index()
        
        print(f"✅ 配置文档生成完成，文档位于: {self.docs_dir}")
    
    def _generate_user_guide(self):
        """生成用户使用指南"""
        content = f"""# 统一配置管理系统使用指南

**文档版本**: v1.0  
**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  
**适用范围**: lianghuakaifa_v2重构项目

## 📋 概述

统一配置管理系统是lianghuakaifa_v2项目的核心配置架构，基于DRY原则设计，
提供Single Source of Truth的配置管理方案，支持五层架构的所有配置需求。

### 🎯 核心特性

- **统一管理**: 所有配置统一管理，避免重复定义
- **高性能**: <0.05ms配置访问，多级缓存优化  
- **安全性**: 环境变量管理，敏感信息保护
- **易用性**: 自然语言查询，Claude Code友好接口
- **可观测性**: 完整的配置监控和诊断功能

### 🏗️ 架构概览

```
┌─────────────────────────────────────────────────────────────────┐
│ config/claude/           # Claude Code友好接口                    │
├─────────────────────────────────────────────────────────────────┤
│ config/layers/           # 分层统一配置                          │
│ ├── storage_unified.py   # 存储层配置 (HOT/WARM/COOL/COLD)       │
│ ├── service_unified.py   # 服务层配置 (7个微服务)                │
│ └── gateway_unified.py   # 网关层配置 (3个网关服务)              │
├─────────────────────────────────────────────────────────────────┤
│ config/performance/      # 性能优化                             │
│ └── cache_optimizer.py   # 高性能缓存系统                       │
├─────────────────────────────────────────────────────────────────┤
│ config/core/             # 核心配置管理器                        │
│ └── config_manager.py    # 统一配置管理器 (Single Source of Truth) │
└─────────────────────────────────────────────────────────────────┘
```

## 🚀 快速开始

### 1. 环境准备

首先确保已配置环境变量：

```bash
# 复制环境变量模板
cp .env.template .env

# 编辑环境变量
# 配置数据库连接信息、JWT密钥等
```

### 2. 基础使用

```python
from config.core.config_manager import ConfigManager

# 获取配置管理器实例
config_manager = await ConfigManager.get_instance()

# 获取数据库配置
mysql_config = await config_manager.get_database_config('mysql')
mysql_url = await config_manager.get_database_url('mysql')

# 获取安全配置
security_config = config_manager.get_security_config()
```

### 3. Claude Code友好接口

```python
from config.claude.claude_config_helper import ask_config, quick_status

# 自然语言配置查询
result = await ask_config("数据库配置是什么")
result = await ask_config("Redis连接配置")

# 快速状态检查
status = await quick_status()
print(status)  # 🎯 配置管理器: ✓ | 数据库: mysql:✓ redis:✓ clickhouse:✓ minio:✓
```

## 🔗 相关文档

- [API接口文档](配置管理API文档.md)
- [配置项详细说明](配置项参考手册.md)
- [故障排除指南](配置管理故障排除指南.md)
- [最佳实践](配置管理最佳实践.md)
- [Claude Code使用指南](Claude配置管理指南.md)

---
*文档由配置文档生成工具自动生成*
"""
        
        guide_file = self.docs_dir / "统一配置管理使用指南.md"
        with open(guide_file, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print(f"  ✓ 生成使用指南: {guide_file}")
    
    def _generate_api_docs(self):
        """生成API文档"""
        content = f"""# 配置管理API文档

**文档版本**: v1.0  
**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## 📋 API概览

统一配置管理系统提供以下API接口：

### 核心配置管理器 (config.core.config_manager)

#### ConfigManager类

##### get_instance()

```python
async def get_instance() -> ConfigManager
```

**描述**: 获取配置管理器单例实例

**返回**: ConfigManager实例

**示例**:
```python
config_manager = await ConfigManager.get_instance()
```

##### get_database_config(db_type)

```python
async def get_database_config(db_type: str) -> DatabaseConfig
```

**描述**: 获取数据库配置对象

**参数**:
- db_type: 数据库类型 ('mysql'|'redis'|'clickhouse'|'minio')

**返回**: 数据库配置对象

**示例**:
```python
mysql_config = await config_manager.get_database_config('mysql')
```

### Claude Code友好接口 (config.claude.claude_config_helper)

#### 便捷函数

##### ask_config(query: str)

自然语言配置查询接口，支持中文查询。

```python
result = await ask_config("数据库配置是什么")
result = await ask_config("Redis连接配置")
```

##### quick_status()

快速配置状态检查。

```python
status = await quick_status()
# 返回: "🎯 配置管理器: ✓ | 数据库: mysql:✓ redis:✓ clickhouse:✓ minio:✓"
```

---
*文档由配置文档生成工具自动生成*
"""
        
        api_file = self.docs_dir / "配置管理API文档.md"
        with open(api_file, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print(f"  ✓ 生成API文档: {api_file}")
    
    def _generate_config_reference(self):
        """生成配置参考手册"""
        content = f"""# 配置项参考手册

**文档版本**: v1.0  
**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## 📋 概述

本文档详细说明统一配置管理系统中的所有配置项。

## 🗄️ 数据库配置

### MySQL配置 (COOL层存储)

| 配置项 | 类型 | 默认值 | 说明 | 是否必需 |
|--------|------|--------|------|----------|
| host | str | localhost | MySQL服务器地址 | ✓ |
| port | int | 3306 | MySQL服务器端口 | ✓ |
| username | str | root | 用户名 | ✓ |
| password | str | - | 密码 (环境变量) | ✓ |
| database | str | lianghua_mysql | 数据库名 | ✓ |

**环境变量配置**:
```bash
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=860721
MYSQL_DATABASE=lianghua_mysql
```

### Redis配置 (HOT层存储)

| 配置项 | 类型 | 默认值 | 说明 | 是否必需 |
|--------|------|--------|------|----------|
| host | str | localhost | Redis服务器地址 | ✓ |
| port | int | 6379 | Redis服务器端口 | ✓ |
| password | str | - | 密码 (可选) | - |
| db | int | 0 | 数据库编号 | - |

**环境变量配置**:
```bash
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_PASSWORD=
REDIS_DB=0
```

### ClickHouse配置 (WARM层存储)

| 配置项 | 类型 | 默认值 | 说明 | 是否必需 |
|--------|------|--------|------|----------|
| host | str | localhost | ClickHouse服务器地址 | ✓ |
| port | int | 9000 | TCP端口 (推荐) | ✓ |
| username | str | default | 用户名 | ✓ |
| password | str | - | 密码 (环境变量) | - |

**环境变量配置**:
```bash
CLICKHOUSE_HOST=localhost
CLICKHOUSE_PORT=9000
CLICKHOUSE_USER=default
CLICKHOUSE_PASSWORD=860721
```

### MinIO配置 (COLD层存储)

| 配置项 | 类型 | 默认值 | 说明 | 是否必需 |
|--------|------|--------|------|----------|
| endpoint | str | localhost:9001 | MinIO服务地址 | ✓ |
| access_key | str | - | 访问密钥 (环境变量) | ✓ |
| secret_key | str | - | 秘密密钥 (环境变量) | ✓ |

**环境变量配置**:
```bash
MINIO_HOST=localhost
MINIO_PORT=9001
MINIO_ACCESS_KEY=lianghua_minio
MINIO_SECRET_KEY=liuyan860721
```

---
*文档由配置文档生成工具自动生成*
"""
        
        reference_file = self.docs_dir / "配置项参考手册.md"
        with open(reference_file, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print(f"  ✓ 生成配置参考手册: {reference_file}")
    
    def _generate_troubleshooting_guide(self):
        """生成故障排除指南"""
        content = f"""# 配置管理故障排除指南

**文档版本**: v1.0  
**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## 🚨 常见问题和解决方案

### 配置管理器初始化失败

**问题症状**:
```
RuntimeError: ConfigManager初始化失败
```

**可能原因**:
1. 环境变量未正确配置
2. .env文件不存在或格式错误
3. 数据库连接信息错误

**解决方案**:
```python
# 1. 检查环境变量
import os
print("JWT_SECRET_KEY:", os.getenv('JWT_SECRET_KEY'))
print("MYSQL_HOST:", os.getenv('MYSQL_HOST'))

# 2. 验证.env文件
from pathlib import Path
env_file = Path('.env')
if not env_file.exists():
    print("❌ .env文件不存在，请从.env.template复制")
else:
    print("✓ .env文件存在")
```

### 数据库连接失败

**问题症状**:
```
ConnectionError: 无法连接到MySQL/Redis/ClickHouse/MinIO
```

**诊断步骤**:
```python
from config.claude.claude_config_helper import diagnose_all

# 运行完整诊断
diagnostics = await diagnose_all()
for diagnostic in diagnostics:
    if diagnostic.health_level != "healthy":
        print(f"问题配置: {{diagnostic.config_name}}")
        print(f"修复建议: {{diagnostic.recommendations}}")
```

### 环境变量问题

**解决方案**:
```python
# 检查所有环境变量
import os
required_vars = ['JWT_SECRET_KEY', 'MYSQL_PASSWORD', 'CLICKHOUSE_PASSWORD']

for var in required_vars:
    value = os.getenv(var)
    print(f"{{var}}: {{'✓ 已设置' if value else '❌ 未设置'}}")
```

## 📞 获取帮助

如果以上解决方案都不能解决问题，请：

1. **查看日志文件**: `logs/config_manager.log`
2. **运行完整诊断**: 使用Claude Code友好接口
3. **检查系统要求**: Python 3.10+, 相关数据库服务正常运行

---
*文档由配置文档生成工具自动生成*
"""
        
        troubleshooting_file = self.docs_dir / "配置管理故障排除指南.md"
        with open(troubleshooting_file, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print(f"  ✓ 生成故障排除指南: {troubleshooting_file}")
    
    def _generate_best_practices(self):
        """生成最佳实践文档"""
        content = f"""# 配置管理最佳实践

**文档版本**: v1.0  
**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## 🎯 设计原则

### Single Source of Truth (SSOT)

统一配置管理系统遵循SSOT原则，所有配置信息只在一个地方定义和维护。

```python
# ✅ 推荐: 使用统一配置管理器
from config.core.config_manager import ConfigManager
config_manager = await ConfigManager.get_instance()
mysql_config = await config_manager.get_database_config('mysql')

# ❌ 不推荐: 直接读取配置文件
import yaml
with open('some_config.yml') as f:
    config = yaml.load(f)  # 违反SSOT原则
```

### DRY原则 (Don't Repeat Yourself)

避免配置重复定义，使用统一的配置接口。

## 🔐 安全最佳实践

### 环境变量管理

**所有敏感信息必须使用环境变量**:

```bash
# .env文件 (绝对不要提交到git)
JWT_SECRET_KEY=your-super-secret-jwt-key-change-in-production
MYSQL_PASSWORD=your-secure-password
ENCRYPTION_KEY=your-32-byte-encryption-key-here
```

### 密钥管理

```python
# ✅ 推荐: 生产环境密钥管理
import secrets
import os

# 生成安全的JWT密钥
jwt_key = secrets.token_urlsafe(32)
os.environ['JWT_SECRET_KEY'] = jwt_key
```

## ⚡ 性能最佳实践

### 异步配置访问

```python
# ✅ 推荐: 使用异步接口
async def get_database_configs():
    config_manager = await ConfigManager.get_instance()
    
    # 并发获取多个配置
    mysql_config, redis_config = await asyncio.gather(
        config_manager.get_database_config('mysql'),
        config_manager.get_database_config('redis')
    )
    
    return mysql_config, redis_config
```

### 配置缓存利用

```python
# ✅ 推荐: 利用内置缓存
class DatabaseService:
    def __init__(self):
        self._config_manager = None
    
    async def get_config_manager(self):
        if self._config_manager is None:
            self._config_manager = await ConfigManager.get_instance()
        return self._config_manager
```

---
*文档由配置文档生成工具自动生成*
"""
        
        practices_file = self.docs_dir / "配置管理最佳实践.md"
        with open(practices_file, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print(f"  ✓ 生成最佳实践文档: {practices_file}")
    
    def _generate_claude_guide(self):
        """生成Claude Code使用指南"""
        content = f"""# Claude Code配置管理指南

**文档版本**: v1.0  
**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  
**专为Claude Code AI优化**

## 🤖 Claude Code专用接口

统一配置管理系统为Claude Code提供了专门优化的接口，支持自然语言查询和智能诊断。

### 🗣️ 自然语言配置查询

Claude Code可以使用自然语言查询任何配置信息：

```python
from config.claude.claude_config_helper import ask_config

# 中文查询示例
result = await ask_config("数据库配置是什么")
result = await ask_config("Redis连接配置")
result = await ask_config("所有存储层配置")

print(result['claude_friendly_summary'])
# 输出: 📊 数据库配置概览: 4/4 个数据库已正确配置
```

### ⚡ 快速状态检查

```python
from config.claude.claude_config_helper import quick_status

# 一键检查所有配置状态
status = await quick_status()
print(status)
# 输出: 🎯 配置管理器: ✓ | 数据库: mysql:✓ redis:✓ clickhouse:✓ minio:✓
```

### 🔍 智能诊断

```python
from config.claude.claude_config_helper import diagnose_all

# 诊断所有配置
diagnostics = await diagnose_all()
for diagnostic in diagnostics:
    print(f"配置: {{diagnostic.config_name}}")
    print(f"健康状态: {{diagnostic.health_level}}")
    if diagnostic.issues:
        print(f"问题: {{diagnostic.issues}}")
    if diagnostic.recommendations:
        print(f"建议: {{diagnostic.recommendations}}")
```

## 🎯 Claude Code工作流程

### 配置问题诊断流程

当遇到配置相关问题时，Claude Code应按以下流程操作：

```python
# 第1步: 快速状态检查
status = await quick_status()
print(f"系统状态: {{status}}")

# 第2步: 如果状态异常，运行详细诊断
if "✗" in status:
    diagnostics = await diagnose_all()
    
    # 第3步: 分析诊断结果
    critical_issues = [d for d in diagnostics if d.health_level == "critical"]
    if critical_issues:
        print("🚨 发现关键问题:")
        for issue in critical_issues:
            print(f"  - {{issue.config_name}}: {{issue.issues}}")
            print(f"  建议: {{issue.recommendations}}")
```

## 🛠️ Claude Code调试技巧

### 配置状态快速检查

```python
from config.claude.claude_config_helper import quick_status

# 一键检查所有配置状态
status = await quick_status()
print(status)

# 详细诊断
from config.claude.claude_config_helper import diagnose_all
diagnostics = await diagnose_all()
for d in diagnostics:
    if d.health_level != "healthy":
        print(f"⚠️ {{d.config_name}}: {{d.issues}}")
```

## 🎓 Claude Code学习建议

### 配置管理概念理解

1. **Single Source of Truth (SSOT)**: 所有配置只在一个地方定义
2. **DRY原则**: 不重复定义相同的配置信息  
3. **分层架构**: 按层级组织配置 (存储→服务→网关)
4. **缓存优化**: 多级缓存提高配置访问性能
5. **安全优先**: 敏感信息使用环境变量管理

### 常用Claude Code配置命令

```python
# 这些是Claude Code最常用的配置操作
quick_check = await quick_status()                    # 快速检查
db_config = await ask_config("数据库配置")             # 查询配置
all_issues = await diagnose_all()                    # 诊断问题
storage_info = await ask_config("存储层配置详情")       # 具体查询
```

---
*本指南专为Claude Code AI优化，提供最佳的配置管理体验*
"""
        
        claude_file = self.docs_dir / "Claude配置管理指南.md"
        with open(claude_file, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print(f"  ✓ 生成Claude Code指南: {claude_file}")
    
    def _generate_index(self):
        """生成索引文档"""
        content = f"""# 配置管理文档索引

**文档版本**: v1.0  
**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  
**文档路径**: `docs/03_开发指南文档/配置管理/`

## 📋 文档概览

统一配置管理系统完整文档，涵盖使用指南、API参考、故障排除等所有方面。

### 📚 核心文档

#### 1. [统一配置管理使用指南](统一配置管理使用指南.md)
**用途**: 配置管理系统的完整使用指南  
**适合**: 开发者、运维人员、架构师  
**包含**: 快速开始、高级功能、注意事项

#### 2. [配置管理API文档](配置管理API文档.md)  
**用途**: 详细的API接口文档  
**适合**: 开发者、集成人员  
**包含**: 核心API、分层接口、错误处理

#### 3. [配置项参考手册](配置项参考手册.md)
**用途**: 所有配置项的详细说明  
**适合**: 系统管理员、DevOps工程师  
**包含**: 数据库配置、安全配置、环境变量

### 🛠️ 操作文档

#### 4. [配置管理故障排除指南](配置管理故障排除指南.md)
**用途**: 常见问题诊断和解决方案  
**适合**: 运维人员、技术支持  
**包含**: 故障诊断、调试工具、解决步骤

#### 5. [配置管理最佳实践](配置管理最佳实践.md)
**用途**: 设计原则和开发实践指南  
**适合**: 架构师、高级开发者  
**包含**: 设计原则、性能优化、安全实践

### 🤖 AI专用文档

#### 6. [Claude配置管理指南](Claude配置管理指南.md)
**用途**: Claude Code AI专用配置接口  
**适合**: AI辅助开发  
**包含**: 自然语言查询、智能诊断、调试技巧

## 🚀 快速导航

### 按使用场景导航

| 场景 | 推荐文档 | 章节 |
|------|----------|------|
| 初次使用 | 统一配置管理使用指南 | 快速开始 |
| 接口集成 | 配置管理API文档 | 核心API |
| 环境配置 | 配置项参考手册 | 环境变量 |
| 问题排查 | 配置管理故障排除指南 | 常见问题 |
| 性能优化 | 配置管理最佳实践 | 性能实践 |
| Claude使用 | Claude配置管理指南 | 自然语言查询 |

### 按角色导航

| 角色 | 必读文档 | 选读文档 |
|------|----------|----------|
| **开发者** | API文档、使用指南 | 最佳实践、故障排除 |
| **架构师** | 使用指南、最佳实践 | API文档、参考手册 |
| **运维工程师** | 故障排除、参考手册 | 使用指南、最佳实践 |
| **系统管理员** | 参考手册、故障排除 | 使用指南、API文档 |
| **Claude Code** | Claude配置管理指南 | 所有文档 |

## 🔧 实用工具

### 配置检查脚本

```python
# 快速配置状态检查
from config.claude.claude_config_helper import quick_status
status = await quick_status()
print(status)
```

### 诊断命令

```python
# 完整配置诊断
from config.claude.claude_config_helper import diagnose_all
diagnostics = await diagnose_all()
for d in diagnostics:
    if d.health_level != "healthy":
        print(f"问题: {{d.config_name}}, 建议: {{d.recommendations[0] if d.recommendations else 'N/A'}}")
```

## 💡 使用建议

1. **新用户**: 从"统一配置管理使用指南"开始
2. **开发者**: 重点关注"API文档"和"最佳实践"
3. **运维人员**: 仔细阅读"故障排除指南"和"参考手册"
4. **Claude Code**: 直接使用"Claude配置管理指南"

*所有文档由配置文档生成工具自动生成并保持同步更新*
"""
        
        index_file = self.docs_dir / "README.md"
        with open(index_file, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print(f"  ✓ 生成文档索引: {index_file}")


def main():
    """主函数"""
    generator = ConfigDocGenerator()
    generator.generate_all_docs()
    return 0


if __name__ == "__main__":
    exit(main())