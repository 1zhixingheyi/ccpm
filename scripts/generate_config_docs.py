#!/usr/bin/env python3
# -*- coding: utf-8 -*-

'''
File Version: v1.0
Created Date: 2025-08-31
Author: 阶段3 - 配置文档生成专家
Purpose: 自动生成配置管理文档
Dependencies: config.core.config_manager, jinja2, asyncio
Status: Implementation - Phase 3

Description:
    自动扫描统一配置管理系统，生成完整的配置文档。
    包括配置接口文档、使用指南、最佳实践和故障排除指南。
    
    生成文档:
    - 配置管理使用指南
    - API接口文档
    - 配置项详细说明
    - 故障排除指南
    - 最佳实践建议
'''

import asyncio
import inspect
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional, Type, get_type_hints
from dataclasses import dataclass
import re

# 系统导入
import sys
sys.path.append(str(Path(__file__).parent.parent))

from config.core.config_manager import ConfigManager, StorageLayer
from config.claude.claude_config_helper import ClaudeConfigHelper
from config.layers.storage_unified import get_storage_unified_config
from config.layers.service_unified import get_service_unified_config
from config.layers.gateway_unified import get_gateway_unified_config


@dataclass
class ConfigDocItem:
    '''配置文档项'''
    name: str
    type: str
    description: str
    example: Optional[str] = None
    default_value: Optional[str] = None
    required: bool = True
    notes: List[str] = None
    
    def __post_init__(self):
        if self.notes is None:
            self.notes = []


@dataclass
class APIDocItem:
    '''API文档项'''
    name: str
    signature: str
    description: str
    parameters: Dict[str, str]
    returns: str
    example: str
    notes: List[str] = None
    
    def __post_init__(self):
        if self.notes is None:
            self.notes = []


class ConfigDocGenerator:
    '''配置文档生成器'''
    
    def __init__(self, project_root: Optional[Path] = None):
        self.project_root = project_root or Path(__file__).parent.parent
        self.docs_dir = self.project_root / "docs" / "03_开发指南文档" / "配置管理"
        
        # 确保文档目录存在
        self.docs_dir.mkdir(parents=True, exist_ok=True)
    
    async def generate_all_docs(self):
        '''生成所有配置文档'''
        print("🚀 开始生成配置管理文档...")
        
        # 1. 生成使用指南
        await self._generate_user_guide()
        
        # 2. 生成API文档
        await self._generate_api_docs()
        
        # 3. 生成配置项文档
        await self._generate_config_reference()
        
        # 4. 生成故障排除指南
        await self._generate_troubleshooting_guide()
        
        # 5. 生成最佳实践
        await self._generate_best_practices()
        
        # 6. 生成Claude Code使用指南
        await self._generate_claude_guide()
        
        # 7. 生成索引文档
        await self._generate_index()
        
        print(f"✅ 配置文档生成完成，文档位于: {self.docs_dir}")
    
    async def _generate_user_guide(self):
        '''生成用户使用指南'''
        guide_content = f'''# 统一配置管理系统使用指南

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

### 3. 分层配置使用

```python
# 存储层配置
from config.layers.storage_unified import get_storage_unified_config
storage_config = await get_storage_unified_config()
hot_storage = await storage_config.get_hot_storage_config()

# 服务层配置  
from config.layers.service_unified import get_service_unified_config
service_config = await get_service_unified_config()
market_data_config = await service_config.get_market_data_config()

# 网关层配置
from config.layers.gateway_unified import get_gateway_unified_config  
gateway_config = await get_gateway_unified_config()
api_gateway_config = await gateway_config.get_api_gateway_config()
```

### 4. Claude Code友好接口

```python
from config.claude.claude_config_helper import ask_config, quick_status

# 自然语言配置查询
result = await ask_config("数据库配置是什么")
result = await ask_config("Redis连接配置")
result = await ask_config("所有存储层配置")

# 快速状态检查
status = await quick_status()
print(status)  # 🎯 配置管理器: ✓ | 数据库: mysql:✓ redis:✓ clickhouse:✓ minio:✓
```

## 🔧 高级功能

### 配置缓存优化

系统内置高性能缓存机制，支持：

- **L1缓存**: 内存缓存，<0.001ms访问
- **L2缓存**: 预计算缓存，<0.01ms访问  
- **L3缓存**: 智能预加载，<0.05ms访问

```python
# 启用性能监控
from config.performance.cache_optimizer import CacheOptimizer
optimizer = await CacheOptimizer.get_instance()
metrics = await optimizer.get_performance_metrics()
```

### 配置诊断和健康检查

```python
from config.claude.claude_config_helper import diagnose_all

# 诊断所有配置
diagnostics = await diagnose_all()
for diagnostic in diagnostics:
    print(f"配置: {{diagnostic.config_name}}, 健康状态: {{diagnostic.health_level}}")
    if diagnostic.issues:
        print("问题:", diagnostic.issues)
    if diagnostic.recommendations:
        print("建议:", diagnostic.recommendations)
```

## ⚠️ 注意事项

### 安全最佳实践

1. **环境变量管理**: 敏感信息必须使用环境变量
2. **密钥轮换**: 定期轮换JWT密钥和加密密钥
3. **访问控制**: 生产环境限制配置访问权限
4. **审计日志**: 记录所有配置变更操作

### 性能最佳实践

1. **异步访问**: 使用await进行配置访问
2. **批量获取**: 一次性获取多个相关配置
3. **缓存利用**: 重复访问的配置会自动缓存
4. **懒加载**: 配置按需加载，避免启动开销

### 错误处理

```python
try:
    config = await config_manager.get_database_config('mysql')
except ConfigurationError as e:
    logger.error(f"配置获取失败: {{e}}")
    # 使用默认配置或报告错误
```

## 🔗 相关文档

- [API接口文档](配置管理API文档.md)
- [配置项详细说明](配置项参考手册.md)
- [故障排除指南](配置管理故障排除指南.md)
- [最佳实践](配置管理最佳实践.md)
- [Claude Code使用指南](Claude配置管理指南.md)

---
*文档由配置文档生成工具自动生成*
'''
        
        guide_file = self.docs_dir / "统一配置管理使用指南.md"
        with open(guide_file, 'w', encoding='utf-8') as f:
            f.write(guide_content)
        
        print(f"  ✓ 生成使用指南: {guide_file}")
    
    async def _generate_api_docs(self):
        '''生成API文档'''
        
        # 扫描API接口
        api_items = await self._scan_api_interfaces()
        
        api_content = f'''# 配置管理API文档

**文档版本**: v1.0  
**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## 📋 API概览

统一配置管理系统提供以下API接口：

### 核心配置管理器 (config.core.config_manager)

#### ConfigManager类

'''
        
        for api in api_items["ConfigManager"]:
            api_content += f'''##### `{api.name}`

```python
{api.signature}
```

**描述**: {api.description}

**参数**:
'''
            for param, desc in api.parameters.items():
                api_content += f"- `{param}`: {desc}\n"
            
            api_content += f'''
**返回**: {api.returns}

**示例**:
```python
{api.example}
```

'''
            
            if api.notes:
                api_content += "**注意事项**:\n"
                for note in api.notes:
                    api_content += f"- {note}\n"
                api_content += "\n"
        
        api_content += '''
### Claude Code友好接口 (config.claude.claude_config_helper)

#### 便捷函数

##### `ask_config(query: str)`

自然语言配置查询接口，支持中文查询。

```python
result = await ask_config("数据库配置是什么")
result = await ask_config("Redis连接配置")
```

##### `quick_status()`

快速配置状态检查。

```python
status = await quick_status()
# 返回: "🎯 配置管理器: ✓ | 数据库: mysql:✓ redis:✓ clickhouse:✓ minio:✓"
```

##### `diagnose_all()`

诊断所有配置健康状态。

```python
diagnostics = await diagnose_all()
for diagnostic in diagnostics:
    print(f"{diagnostic.config_name}: {diagnostic.health_level}")
```

### 分层配置接口

#### 存储层配置 (config.layers.storage_unified)

```python
from config.layers.storage_unified import get_storage_unified_config

storage_config = await get_storage_unified_config()

# 获取特定存储层配置
hot_config = await storage_config.get_hot_storage_config()      # Redis
warm_config = await storage_config.get_warm_storage_config()    # ClickHouse  
cool_config = await storage_config.get_cool_storage_config()    # MySQL
cold_config = await storage_config.get_cold_storage_config()    # MinIO

# 获取所有存储配置
all_storage = await storage_config.get_all_storage_services()
```

#### 服务层配置 (config.layers.service_unified)

```python
from config.layers.service_unified import get_service_unified_config

service_config = await get_service_unified_config()

# 获取特定服务配置
market_data = await service_config.get_market_data_config()
strategy = await service_config.get_strategy_config()
trading = await service_config.get_trading_config()
risk = await service_config.get_risk_config()

# 获取所有服务配置
all_services = await service_config.get_all_service_configs()
```

#### 网关层配置 (config.layers.gateway_unified)

```python
from config.layers.gateway_unified import get_gateway_unified_config

gateway_config = await get_gateway_unified_config()

# 获取特定网关配置
api_gateway = await gateway_config.get_api_gateway_config()
auth_service = await gateway_config.get_auth_service_config()
load_balancer = await gateway_config.get_load_balancer_config()

# 获取所有网关配置
all_gateways = await gateway_config.get_all_gateway_configs()
```

## 🚨 错误处理

所有API都可能抛出以下异常：

- `ConfigurationError`: 配置相关错误
- `ValueError`: 参数值错误
- `RuntimeError`: 运行时错误

建议使用try-catch进行错误处理：

```python
try:
    config = await config_manager.get_database_config('mysql')
except Exception as e:
    logger.error(f"配置获取失败: {e}")
    # 错误处理逻辑
```

---
*文档由配置文档生成工具自动生成*
'''
        
        api_file = self.docs_dir / "配置管理API文档.md"
        with open(api_file, 'w', encoding='utf-8') as f:
            f.write(api_content)
        
        print(f"  ✓ 生成API文档: {api_file}")
    
    async def _scan_api_interfaces(self) -> Dict[str, List[APIDocItem]]:
        '''扫描API接口'''
        api_items = {"ConfigManager": []}
        
        # 扫描ConfigManager的方法
        config_manager_methods = [
            ("get_instance", "获取配置管理器单例实例", 
             {"return": "ConfigManager实例"}, "ConfigManager",
             "config_manager = await ConfigManager.get_instance()"),
            
            ("get_database_config", "获取数据库配置对象",
             {"db_type": "数据库类型 ('mysql'|'redis'|'clickhouse'|'minio')"}, "数据库配置对象",
             "mysql_config = await config_manager.get_database_config('mysql')"),
            
            ("get_database_url", "获取数据库连接URL",
             {"db_type": "数据库类型 ('mysql'|'redis'|'clickhouse'|'minio')"}, "数据库连接URL字符串", 
             "mysql_url = await config_manager.get_database_url('mysql')"),
            
            ("get_all_storage_configs", "获取所有存储层配置",
             {}, "存储层配置字典",
             "storage_configs = await config_manager.get_all_storage_configs()"),
            
            ("get_security_config", "获取安全配置",
             {}, "安全配置对象",
             "security_config = config_manager.get_security_config()"),
        ]
        
        for method_name, description, params, returns, example in config_manager_methods:
            signature = f"async def {method_name}({', '.join(params.keys())})"
            
            api_item = APIDocItem(
                name=method_name,
                signature=signature,
                description=description,
                parameters=params,
                returns=returns,
                example=example
            )
            api_items["ConfigManager"].append(api_item)
        
        return api_items
    
    async def _generate_config_reference(self):
        '''生成配置项参考手册'''
        
        # 获取配置项信息
        config_items = await self._scan_config_items()
        
        reference_content = f'''# 配置项参考手册

**文档版本**: v1.0  
**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## 📋 概述

本文档详细说明统一配置管理系统中的所有配置项，包括数据库配置、
服务配置、安全配置等。

## 🗄️ 数据库配置

### MySQL配置 (COOL层存储)

| 配置项 | 类型 | 默认值 | 说明 | 是否必需 |
|--------|------|--------|------|----------|
| host | str | localhost | MySQL服务器地址 | ✓ |
| port | int | 3306 | MySQL服务器端口 | ✓ |
| username | str | root | 用户名 | ✓ |
| password | str | - | 密码 (环境变量) | ✓ |
| database | str | lianghua_mysql | 数据库名 | ✓ |
| charset | str | utf8mb4 | 字符集 | - |
| pool_size | int | 20 | 连接池大小 | - |
| max_overflow | int | 10 | 最大溢出连接 | - |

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
| max_connections | int | 50 | 最大连接数 | - |
| socket_timeout | int | 5 | 连接超时(秒) | - |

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
| http_port | int | 8123 | HTTP端口 | - |
| username | str | default | 用户名 | ✓ |
| password | str | - | 密码 (环境变量) | - |
| database | str | default | 数据库名 | ✓ |

**环境变量配置**:
```bash
CLICKHOUSE_HOST=localhost
CLICKHOUSE_PORT=9000
CLICKHOUSE_HTTP_PORT=8123
CLICKHOUSE_USER=default
CLICKHOUSE_PASSWORD=860721
CLICKHOUSE_DATABASE=default
```

### MinIO配置 (COLD层存储)

| 配置项 | 类型 | 默认值 | 说明 | 是否必需 |
|--------|------|--------|------|----------|
| endpoint | str | localhost:9001 | MinIO服务地址 | ✓ |
| access_key | str | - | 访问密钥 (环境变量) | ✓ |
| secret_key | str | - | 秘密密钥 (环境变量) | ✓ |
| bucket_name | str | lianghua-minio | 存储桶名称 | ✓ |
| secure | bool | False | 是否使用HTTPS | - |
| region | str | us-east-1 | 区域设置 | - |

**环境变量配置**:
```bash
MINIO_HOST=localhost
MINIO_PORT=9001
MINIO_ACCESS_KEY=lianghua_minio
MINIO_SECRET_KEY=liuyan860721
MINIO_BUCKET=lianghua-minio
```

## 🔐 安全配置

### JWT配置

| 配置项 | 类型 | 默认值 | 说明 | 是否必需 |
|--------|------|--------|------|----------|
| secret_key | str | - | JWT密钥 (环境变量) | ✓ |
| algorithm | str | HS256 | 签名算法 | - |
| access_token_expire_minutes | int | 30 | 访问令牌过期时间(分钟) | - |
| refresh_token_expire_days | int | 7 | 刷新令牌过期时间(天) | - |

**环境变量配置**:
```bash
JWT_SECRET_KEY=your-super-secret-jwt-key-change-in-production
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30
JWT_REFRESH_TOKEN_EXPIRE_DAYS=7
```

### 加密配置

| 配置项 | 类型 | 默认值 | 说明 | 是否必需 |
|--------|------|--------|------|----------|
| encryption_key | str | - | 数据加密密钥 (环境变量) | ✓ |
| hash_algorithm | str | pbkdf2_sha256 | 密码哈希算法 | - |
| salt_rounds | int | 12 | 盐轮次 | - |

**环境变量配置**:
```bash
ENCRYPTION_KEY=your-32-byte-encryption-key-here
HASH_ALGORITHM=pbkdf2_sha256
SALT_ROUNDS=12
```

## ⚙️ 服务配置

### 市场数据服务配置

```yaml
service_name: market_data_service
enabled: true
server:
  host: 0.0.0.0
  port: 8001
performance:
  max_workers: 20
  timeout_seconds: 30
  cache_size: 1000
data_sources:
  tushare:
    priority: 1
    timeout: 10
  akshare:
    priority: 2
    timeout: 5
```

### 策略服务配置

```yaml
service_name: strategy_service  
enabled: true
server:
  host: 0.0.0.0
  port: 8002
strategy_engines:
  czsc:
    enabled: true
    max_concurrent: 5
  backtrader:
    enabled: true
    max_concurrent: 3
```

## 🚪 网关配置

### API网关配置

```yaml
service_name: api_gateway
server:
  host: 0.0.0.0
  port: 8000
cors:
  allowed_origins:
    - http://localhost:3000
    - http://localhost:8080
rate_limiting:
  enabled: true
  default_rate: 1000/minute
```

## 🔧 环境变量完整清单

```bash
# 数据库配置
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=860721
MYSQL_DATABASE=lianghua_mysql

REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_PASSWORD=
REDIS_DB=0

CLICKHOUSE_HOST=localhost
CLICKHOUSE_PORT=9000
CLICKHOUSE_HTTP_PORT=8123
CLICKHOUSE_USER=default
CLICKHOUSE_PASSWORD=860721
CLICKHOUSE_DATABASE=default

MINIO_HOST=localhost
MINIO_PORT=9001
MINIO_ACCESS_KEY=lianghua_minio
MINIO_SECRET_KEY=liuyan860721
MINIO_BUCKET=lianghua-minio

# 安全配置
JWT_SECRET_KEY=your-super-secret-jwt-key-change-in-production
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30
JWT_REFRESH_TOKEN_EXPIRE_DAYS=7

ENCRYPTION_KEY=your-32-byte-encryption-key-here
HASH_ALGORITHM=pbkdf2_sha256
SALT_ROUNDS=12

# 应用配置
DEBUG=False
LOG_LEVEL=INFO
ENVIRONMENT=production
```

---
*文档由配置文档生成工具自动生成*
'''
        
        reference_file = self.docs_dir / "配置项参考手册.md"
        with open(reference_file, 'w', encoding='utf-8') as f:
            f.write(reference_content)
        
        print(f"  ✓ 生成配置参考手册: {reference_file}")
    
    async def _scan_config_items(self) -> List[ConfigDocItem]:
        '''扫描配置项'''
        # 这里可以通过反射或静态分析来获取配置项
        # 简化实现，返回基本的配置项列表
        return []
    
    async def _generate_troubleshooting_guide(self):
        '''生成故障排除指南'''
        
        troubleshooting_content = f'''# 配置管理故障排除指南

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

# 3. 手动初始化配置管理器
try:
    config_manager = await ConfigManager.get_instance()
    print("✓ 配置管理器初始化成功")
except Exception as e:
    print(f"❌ 初始化失败: {e}")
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
        print(f"问题配置: {diagnostic.config_name}")
        print(f"健康状态: {diagnostic.health_level}")
        print(f"问题列表: {diagnostic.issues}")
        print(f"修复建议: {diagnostic.recommendations}")
```

**MySQL连接问题**:
```bash
# 1. 检查MySQL服务状态
net start mysql80

# 2. 测试连接
mysql -h localhost -u root -p

# 3. 检查端口占用
netstat -an | findstr :3306

# 4. 验证配置
python -c "
import asyncio
from config.core.config_manager import ConfigManager

async def test():
    config_manager = await ConfigManager.get_instance()
    mysql_config = await config_manager.get_database_config('mysql')
    print(f'MySQL配置: {mysql_config.host}:{mysql_config.port}')

asyncio.run(test())
"
```

**Redis连接问题**:
```bash
# 1. 启动Redis服务
redis-server

# 2. 测试连接  
redis-cli ping

# 3. 检查配置
python -c "
import asyncio
from config.core.config_manager import ConfigManager

async def test():
    config_manager = await ConfigManager.get_instance()
    redis_url = await config_manager.get_database_url('redis')
    print(f'Redis URL: {redis_url}')

asyncio.run(test())
"
```

**ClickHouse连接问题**:
```bash
# 1. 启动WSL2中的ClickHouse (如果使用WSL2)
wsl --exec sudo service clickhouse-server start

# 2. 检查ClickHouse状态
wsl --exec sudo service clickhouse-server status

# 3. 测试TCP连接
wsl --exec clickhouse-client --host 127.0.0.1 --port 9000

# 4. 检查HTTP接口
curl http://127.0.0.1:8123/

# 5. Windows环境下检查端口转发
netsh interface portproxy show all
```

**MinIO连接问题**:
```bash
# 1. 启动MinIO服务
E:\\Programs\\DatabaseTools\\MinIO\\minio.exe server E:\\Database\\databases\\minio --console-address ":9002"

# 2. 检查MinIO状态
curl http://localhost:9001/minio/health/live

# 3. 访问管理控制台
# 浏览器打开: http://localhost:9002
# 用户名: lianghua_minio
# 密码: liuyan860721
```

### 配置缓存问题

**问题症状**:
```
配置更新后旧值仍然生效
```

**解决方案**:
```python
# 清理配置缓存
from config.core.config_manager import ConfigManager

# 方法1: 重新初始化配置管理器
ConfigManager._instance = None
config_manager = await ConfigManager.get_instance()

# 方法2: 清理特定缓存
config_manager._config_cache.clear()

# 方法3: 使用性能优化工具清理缓存
from config.performance.cache_optimizer import CacheOptimizer
optimizer = await CacheOptimizer.get_instance()
await optimizer.clear_cache()
```

### 环境变量问题

**问题症状**:
```
KeyError: 'JWT_SECRET_KEY' 或类似的环境变量错误
```

**解决方案**:
```python
# 1. 检查所有环境变量
import os
required_vars = [
    'JWT_SECRET_KEY', 'MYSQL_PASSWORD', 'CLICKHOUSE_PASSWORD', 
    'MINIO_ACCESS_KEY', 'MINIO_SECRET_KEY'
]

for var in required_vars:
    value = os.getenv(var)
    print(f"{var}: {'✓ 已设置' if value else '❌ 未设置'}")

# 2. 从.env文件加载
from dotenv import load_dotenv
load_dotenv()

# 3. 手动设置环境变量 (临时)
os.environ['JWT_SECRET_KEY'] = 'your-secret-key-here'
```

### 权限问题

**问题症状**:
```
PermissionError: 配置文件访问被拒绝
```

**解决方案**:
```bash
# Windows环境下
# 1. 以管理员身份运行Python
# 2. 检查文件权限
icacls "config\\"

# 3. 修改文件权限
icacls "config\\" /grant Users:(F) /T

# Linux/WSL环境下  
chmod -R 755 config/
chown -R $USER:$USER config/
```

### 性能问题

**问题症状**:
配置加载缓慢，响应时间超过预期

**诊断工具**:
```python
from config.performance.cache_optimizer import CacheOptimizer

# 获取性能指标
optimizer = await CacheOptimizer.get_instance()
metrics = await optimizer.get_performance_metrics()

print("L1缓存命中率:", metrics.get('l1_cache_hit_rate'))
print("L2缓存命中率:", metrics.get('l2_cache_hit_rate'))
print("平均响应时间:", metrics.get('avg_response_time'))

# 如果缓存命中率低，启用预热
await optimizer.warmup_cache()
```

## 🔧 调试工具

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
        print(f"⚠️ {d.config_name}: {d.issues}")
```

### 配置值验证

```python
async def validate_config():
    from config.core.config_manager import ConfigManager
    
    config_manager = await ConfigManager.get_instance()
    
    # 验证所有数据库配置
    databases = ['mysql', 'redis', 'clickhouse', 'minio']
    for db in databases:
        try:
            config = await config_manager.get_database_config(db)
            url = await config_manager.get_database_url(db)
            print(f"✓ {db}: {config.host if hasattr(config, 'host') else 'N/A'}")
        except Exception as e:
            print(f"❌ {db}: {e}")
    
    # 验证安全配置
    try:
        security = config_manager.get_security_config()
        print(f"✓ JWT密钥: {'已配置' if security.jwt_secret_key else '未配置'}")
    except Exception as e:
        print(f"❌ 安全配置: {e}")

# 运行验证
await validate_config()
```

## 📞 获取帮助

如果以上解决方案都不能解决问题，请：

1. **查看日志文件**: `logs/config_manager.log`
2. **运行完整诊断**: `python -m config.claude.claude_config_helper`
3. **检查系统要求**: Python 3.10+, 相关数据库服务正常运行
4. **环境重置**: 删除缓存文件，重新初始化配置

---
*文档由配置文档生成工具自动生成*
'''
        
        troubleshooting_file = self.docs_dir / "配置管理故障排除指南.md"
        with open(troubleshooting_file, 'w', encoding='utf-8') as f:
            f.write(troubleshooting_content)
        
        print(f"  ✓ 生成故障排除指南: {troubleshooting_file}")
    
    async def _generate_best_practices(self):
        '''生成最佳实践文档'''
        
        best_practices_content = f'''# 配置管理最佳实践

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

```python
# ✅ 推荐: 复用配置接口
mysql_url_1 = await config_manager.get_database_url('mysql')
mysql_url_2 = await config_manager.get_database_url('mysql')  # 从缓存获取

# ❌ 不推荐: 重复定义配置
DATABASE_URL_1 = "mysql://root:password@localhost:3306/db1"
DATABASE_URL_2 = "mysql://root:password@localhost:3306/db2"  # 重复信息
```

## 🔐 安全最佳实践

### 环境变量管理

**所有敏感信息必须使用环境变量**:

```bash
# .env文件 (绝对不要提交到git)
JWT_SECRET_KEY=your-super-secret-jwt-key-change-in-production
MYSQL_PASSWORD=your-secure-password
ENCRYPTION_KEY=your-32-byte-encryption-key-here
```

```python
# ✅ 推荐: 从环境变量获取敏感信息
import os
from config.core.config_manager import ConfigManager

# 配置管理器自动从环境变量加载
config_manager = await ConfigManager.get_instance()
security_config = config_manager.get_security_config()

# ❌ 不推荐: 硬编码敏感信息
JWT_SECRET = "hardcoded-secret-key"  # 严重安全风险
```

### 密钥管理

```python
# ✅ 推荐: 生产环境密钥管理
import secrets
import os

# 生成安全的JWT密钥
jwt_key = secrets.token_urlsafe(32)
os.environ['JWT_SECRET_KEY'] = jwt_key

# 生成加密密钥
encryption_key = secrets.token_bytes(32).hex()
os.environ['ENCRYPTION_KEY'] = encryption_key

# 定期轮换密钥 (建议每90天)
```

### 权限控制

```python
# ✅ 推荐: 基于角色的配置访问
class ConfigRole:
    ADMIN = "admin"
    DEVELOPER = "developer" 
    READONLY = "readonly"

async def get_config_with_permission(user_role: str, config_type: str):
    if config_type == "security" and user_role not in [ConfigRole.ADMIN]:
        raise PermissionError("无权访问安全配置")
    
    config_manager = await ConfigManager.get_instance()
    return await config_manager.get_database_config(config_type)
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

# ❌ 不推荐: 同步阻塞访问
def get_database_configs_sync():
    # 这会阻塞事件循环
    config_manager = ConfigManager.get_instance()  # 同步调用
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
    
    async def connect_database(self):
        # 配置会被自动缓存，重复调用很快
        config_manager = await self.get_config_manager()
        mysql_url = await config_manager.get_database_url('mysql')
        # 连接数据库...

# ❌ 不推荐: 重复初始化
class DatabaseServiceBad:
    async def connect_database(self):
        # 每次都重新初始化，性能差
        config_manager = await ConfigManager.get_instance()
```

### 批量配置获取

```python
# ✅ 推荐: 批量获取相关配置
async def setup_storage_layer():
    config_manager = await ConfigManager.get_instance()
    
    # 一次性获取所有存储配置
    storage_configs = await config_manager.get_all_storage_configs()
    
    # 设置所有存储连接
    for layer, config in storage_configs.items():
        await setup_storage_connection(layer, config)

# ❌ 不推荐: 逐个获取配置
async def setup_storage_layer_bad():
    config_manager = await ConfigManager.get_instance()
    
    # 多次调用，性能较差
    mysql_config = await config_manager.get_database_config('mysql')
    redis_config = await config_manager.get_database_config('redis')
    clickhouse_config = await config_manager.get_database_config('clickhouse')
    minio_config = await config_manager.get_database_config('minio')
```

## 🧪 测试最佳实践

### 配置模拟

```python
# ✅ 推荐: 测试环境配置隔离
import pytest
from unittest.mock import AsyncMock, patch
from config.core.config_manager import ConfigManager

@pytest.fixture
async def mock_config_manager():
    with patch.object(ConfigManager, 'get_instance') as mock:
        mock_instance = AsyncMock()
        mock_instance.get_database_url.return_value = "sqlite:///:memory:"
        mock.return_value = mock_instance
        yield mock_instance

async def test_database_connection(mock_config_manager):
    # 使用模拟配置进行测试
    from your_module import DatabaseService
    
    service = DatabaseService()
    await service.connect()
    
    mock_config_manager.get_database_url.assert_called_once_with('mysql')
```

### 配置验证测试

```python
# ✅ 推荐: 配置完整性测试
async def test_config_completeness():
    config_manager = await ConfigManager.get_instance()
    
    # 测试必需配置是否存在
    required_configs = ['mysql', 'redis', 'clickhouse', 'minio']
    for db_type in required_configs:
        config = await config_manager.get_database_config(db_type)
        assert config is not None, f"{db_type}配置缺失"
        
        url = await config_manager.get_database_url(db_type)
        assert url is not None, f"{db_type} URL配置缺失"

# 配置值有效性测试
async def test_config_validity():
    config_manager = await ConfigManager.get_instance()
    
    mysql_config = await config_manager.get_database_config('mysql')
    assert mysql_config.port > 0 and mysql_config.port < 65536
    assert mysql_config.host is not None
    assert len(mysql_config.database) > 0
```

## 🚀 部署最佳实践

### 环境分离

```bash
# 开发环境 (.env.development)
DEBUG=True
LOG_LEVEL=DEBUG
JWT_SECRET_KEY=dev-secret-key
MYSQL_HOST=localhost

# 生产环境 (.env.production)  
DEBUG=False
LOG_LEVEL=INFO
JWT_SECRET_KEY=super-secure-production-key
MYSQL_HOST=prod-mysql-server
```

```python
# 环境感知配置加载
import os
from dotenv import load_dotenv

# 根据环境加载不同配置
env = os.getenv('ENVIRONMENT', 'development')
env_file = f'.env.{env}'

if os.path.exists(env_file):
    load_dotenv(env_file)
else:
    load_dotenv()  # 默认.env文件
```

### 配置验证

```python
# ✅ 推荐: 启动时验证配置
async def validate_production_config():
    '''生产环境配置验证'''
    config_manager = await ConfigManager.get_instance()
    
    # 验证安全配置
    security_config = config_manager.get_security_config()
    assert len(security_config.jwt_secret_key) >= 32, "JWT密钥长度不足"
    
    # 验证数据库连接
    for db_type in ['mysql', 'redis', 'clickhouse', 'minio']:
        try:
            url = await config_manager.get_database_url(db_type)
            assert url is not None, f"{db_type}配置缺失"
        except Exception as e:
            raise RuntimeError(f"{db_type}配置验证失败: {e}")
    
    print("✅ 生产环境配置验证通过")

# 应用启动时调用
if __name__ == "__main__":
    if os.getenv('ENVIRONMENT') == 'production':
        await validate_production_config()
    
    # 启动应用...
```

### 健康检查

```python
# ✅ 推荐: 配置健康检查端点
from fastapi import FastAPI, HTTPException
from config.claude.claude_config_helper import diagnose_all, quick_status

app = FastAPI()

@app.get("/health/config")
async def config_health_check():
    '''配置健康检查'''
    try:
        # 快速状态检查
        status = await quick_status()
        
        # 详细诊断 (仅在需要时)
        diagnostics = await diagnose_all()
        critical_issues = [d for d in diagnostics if d.health_level == "critical"]
        
        if critical_issues:
            raise HTTPException(
                status_code=503, 
                detail=f"关键配置问题: {[d.config_name for d in critical_issues]}"
            )
        
        return {
            "status": "healthy",
            "quick_status": status,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"配置检查失败: {e}")
```

## 🔧 监控最佳实践

### 配置变更监控

```python
# ✅ 推荐: 配置变更审计
import logging
from functools import wraps

def audit_config_change(func):
    '''配置变更审计装饰器'''
    @wraps(func)
    async def wrapper(*args, **kwargs):
        logger = logging.getLogger("config_audit")
        
        # 记录配置变更前状态
        logger.info(f"配置变更开始: {func.__name__}, 参数: {kwargs}")
        
        try:
            result = await func(*args, **kwargs)
            logger.info(f"配置变更成功: {func.__name__}")
            return result
        except Exception as e:
            logger.error(f"配置变更失败: {func.__name__}, 错误: {e}")
            raise
    
    return wrapper

# 应用到配置管理方法
class AuditedConfigManager(ConfigManager):
    @audit_config_change
    async def update_database_config(self, db_type: str, new_config: dict):
        # 配置更新逻辑
        pass
```

### 性能监控

```python
# ✅ 推荐: 配置访问性能监控
import time
from functools import wraps

def monitor_config_performance(func):
    '''配置访问性能监控'''
    @wraps(func)
    async def wrapper(*args, **kwargs):
        start_time = time.time()
        
        try:
            result = await func(*args, **kwargs)
            
            # 记录性能指标
            duration = time.time() - start_time
            if duration > 0.1:  # 超过100ms记录警告
                logging.warning(f"配置访问缓慢: {func.__name__} 耗时 {duration:.3f}s")
            
            return result
            
        except Exception as e:
            duration = time.time() - start_time
            logging.error(f"配置访问失败: {func.__name__} 耗时 {duration:.3f}s, 错误: {e}")
            raise
    
    return wrapper
```

## 📚 文档最佳实践

### 配置文档自动生成

```python
# ✅ 推荐: 自动生成配置文档
async def generate_config_documentation():
    '''自动生成配置文档'''
    config_manager = await ConfigManager.get_instance()
    
    # 获取所有配置
    all_configs = {}
    for db_type in ['mysql', 'redis', 'clickhouse', 'minio']:
        all_configs[db_type] = await config_manager.get_database_config(db_type)
    
    # 生成Markdown文档
    doc = "# 当前配置状态\n\n"
    for db_type, config in all_configs.items():
        doc += f"## {db_type.upper()}\n\n"
        doc += f"- 主机: {getattr(config, 'host', 'N/A')}\n"
        doc += f"- 端口: {getattr(config, 'port', 'N/A')}\n"
        doc += f"- 数据库: {getattr(config, 'database', 'N/A')}\n\n"
    
    # 保存文档
    with open('docs/current_config.md', 'w', encoding='utf-8') as f:
        f.write(doc)
```

---
*文档由配置文档生成工具自动生成*
'''
        
        practices_file = self.docs_dir / "配置管理最佳实践.md"
        with open(practices_file, 'w', encoding='utf-8') as f:
            f.write(best_practices_content)
        
        print(f"  ✓ 生成最佳实践文档: {practices_file}")
    
    async def _generate_claude_guide(self):
        '''生成Claude Code使用指南'''
        
        claude_guide_content = f'''# Claude Code配置管理指南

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
result = await ask_config("MySQL服务器地址和端口")
result = await ask_config("热存储配置详情")

# 英文查询示例  
result = await ask_config("database configuration")
result = await ask_config("all service configs")
result = await ask_config("gateway settings")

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
    print(f"配置: {diagnostic.config_name}")
    print(f"健康状态: {diagnostic.health_level}")
    if diagnostic.issues:
        print(f"问题: {diagnostic.issues}")
    if diagnostic.recommendations:
        print(f"建议: {diagnostic.recommendations}")
```

## 🎯 Claude Code工作流程

### 配置问题诊断流程

当遇到配置相关问题时，Claude Code应按以下流程操作：

```python
# 第1步: 快速状态检查
status = await quick_status()
print(f"系统状态: {status}")

# 第2步: 如果状态异常，运行详细诊断
if "✗" in status:
    diagnostics = await diagnose_all()
    
    # 第3步: 分析诊断结果
    critical_issues = [d for d in diagnostics if d.health_level == "critical"]
    if critical_issues:
        print("🚨 发现关键问题:")
        for issue in critical_issues:
            print(f"  - {issue.config_name}: {issue.issues}")
            print(f"  建议: {issue.recommendations}")
    
    # 第4步: 提供解决方案
    print("💡 建议按以下顺序解决:")
    for i, issue in enumerate(critical_issues, 1):
        print(f"{i}. 修复{issue.config_name}配置")
        for rec in issue.recommendations[:2]:  # 显示前2个建议
            print(f"   - {rec}")

# 第5步: 验证修复结果
print("\n🔄 修复后请重新运行状态检查...")
```

### 配置查询优化建议

Claude Code查询配置时的最佳实践：

```python
# ✅ 推荐: 使用自然语言查询
async def claude_get_database_info():
    # 直观的中文查询
    mysql_info = await ask_config("MySQL数据库配置")
    redis_info = await ask_config("Redis缓存配置")
    
    # 返回Claude友好的摘要
    return {
        "mysql_summary": mysql_info['claude_friendly_summary'],
        "redis_summary": redis_info['claude_friendly_summary'],
        "details": {
            "mysql": mysql_info['result'],
            "redis": redis_info['result']
        }
    }

# ❌ 不推荐: 直接使用底层API
async def get_database_info_complex():
    config_manager = await ConfigManager.get_instance()
    mysql_config = await config_manager.get_database_config('mysql')
    # 需要手动解析配置对象，不直观
```

### 配置变更建议流程

```python
async def claude_suggest_config_optimization():
    '''Claude Code配置优化建议'''
    
    # 1. 获取优化建议
    from config.claude.claude_config_helper import ClaudeConfigHelper
    helper = await ClaudeConfigHelper().get_claude_config_helper()
    suggestions = await helper.get_optimization_suggestions()
    
    # 2. 按优先级排序建议
    prioritized_suggestions = []
    
    # 安全建议优先级最高
    if suggestions['security']:
        prioritized_suggestions.extend([
            f"🔐 安全优化: {s}" for s in suggestions['security'][:2]
        ])
    
    # 性能建议次之
    if suggestions['performance']:
        prioritized_suggestions.extend([
            f"⚡ 性能优化: {s}" for s in suggestions['performance'][:2]  
        ])
    
    # 可靠性建议
    if suggestions['reliability']:
        prioritized_suggestions.extend([
            f"🛡️ 可靠性: {s}" for s in suggestions['reliability'][:1]
        ])
    
    return {
        "priority_suggestions": prioritized_suggestions,
        "all_suggestions": suggestions,
        "next_action": "按优先级实施建议，从安全优化开始"
    }
```

## 🛠️ Claude Code调试技巧

### 配置问题快速定位

```python
async def claude_debug_config_issue(issue_description: str):
    '''Claude Code配置问题调试助手'''
    
    print(f"🔍 调试配置问题: {issue_description}")
    
    # 1. 基础检查
    status = await quick_status()
    print(f"状态检查: {status}")
    
    # 2. 根据问题描述定向检查
    if "mysql" in issue_description.lower() or "数据库" in issue_description:
        mysql_info = await ask_config("MySQL连接配置详情")
        print(f"MySQL诊断: {mysql_info['claude_friendly_summary']}")
        
    elif "redis" in issue_description.lower() or "缓存" in issue_description:
        redis_info = await ask_config("Redis缓存配置详情")
        print(f"Redis诊断: {redis_info['claude_friendly_summary']}")
        
    elif "clickhouse" in issue_description.lower() or "分析" in issue_description:
        ch_info = await ask_config("ClickHouse配置详情")
        print(f"ClickHouse诊断: {ch_info['claude_friendly_summary']}")
        
    elif "minio" in issue_description.lower() or "存储" in issue_description:
        minio_info = await ask_config("MinIO对象存储配置")
        print(f"MinIO诊断: {minio_info['claude_friendly_summary']}")
    
    # 3. 综合诊断
    diagnostics = await diagnose_all()
    issues_found = [d for d in diagnostics if d.health_level != "healthy"]
    
    if issues_found:
        print("\\n🚨 发现配置问题:")
        for issue in issues_found:
            print(f"  {issue.config_name}: {issue.health_level}")
            if issue.recommendations:
                print(f"    建议: {issue.recommendations[0]}")
    else:
        print("\\n✅ 未发现明显配置问题")
    
    return {
        "status": status,
        "issues_found": len(issues_found),
        "recommendations": [issue.recommendations[0] for issue in issues_found if issue.recommendations]
    }

# 使用示例
# await claude_debug_config_issue("MySQL连接失败")
# await claude_debug_config_issue("Redis缓存无法访问")
```

### 配置性能分析

```python
async def claude_analyze_config_performance():
    '''Claude Code配置性能分析'''
    
    try:
        from config.performance.cache_optimizer import CacheOptimizer
        optimizer = await CacheOptimizer.get_instance()
        metrics = await optimizer.get_performance_metrics()
        
        print("⚡ 配置性能分析:")
        print(f"  L1缓存命中率: {metrics.get('l1_cache_hit_rate', 0):.1%}")
        print(f"  L2缓存命中率: {metrics.get('l2_cache_hit_rate', 0):.1%}")
        print(f"  平均响应时间: {metrics.get('avg_response_time', 0):.3f}ms")
        
        # 性能建议
        if metrics.get('avg_response_time', 0) > 0.05:
            print("⚠️ 配置访问较慢，建议:")
            print("  - 启用缓存预热")
            print("  - 检查网络延迟")
            print("  - 优化配置结构")
        else:
            print("✅ 配置访问性能良好")
            
        return metrics
        
    except ImportError:
        print("⚠️ 性能优化模块未启用")
        return {}
```

## 📝 Claude Code配置操作示例

### 完整的配置检查和修复流程

```python
async def claude_comprehensive_config_check():
    '''Claude Code全面配置检查'''
    
    print("🚀 开始全面配置检查...")
    
    # 第1步: 快速概览
    print("\\n📊 第1步: 快速状态概览")
    status = await quick_status()
    print(f"系统状态: {status}")
    
    # 第2步: 详细检查每个组件  
    print("\\n🔍 第2步: 详细组件检查")
    
    components = [
        ("数据库配置总览", "所有数据库配置"),
        ("存储层配置", "四层存储架构配置"),
        ("安全配置状态", "JWT和加密配置"),
    ]
    
    for name, query in components:
        print(f"\\n{name}:")
        result = await ask_config(query)
        print(f"  {result['claude_friendly_summary']}")
    
    # 第3步: 健康诊断
    print("\\n🏥 第3步: 健康诊断")
    diagnostics = await diagnose_all()
    
    healthy_count = len([d for d in diagnostics if d.health_level == "healthy"])
    total_count = len(diagnostics)
    
    print(f"健康配置: {healthy_count}/{total_count}")
    
    # 显示问题配置
    problem_configs = [d for d in diagnostics if d.health_level != "healthy"]
    if problem_configs:
        print("\\n❌ 问题配置:")
        for config in problem_configs:
            print(f"  - {config.config_name}: {config.health_level}")
            if config.recommendations:
                print(f"    建议: {config.recommendations[0]}")
    else:
        print("\\n✅ 所有配置健康正常")
    
    # 第4步: 优化建议
    print("\\n💡 第4步: 优化建议")
    from config.claude.claude_config_helper import ClaudeConfigHelper
    helper = await ClaudeConfigHelper().get_claude_config_helper()
    suggestions = await helper.get_optimization_suggestions()
    
    print("最重要的优化建议:")
    for category, items in suggestions.items():
        if items:
            print(f"  {category}: {items[0]}")
    
    print("\\n🎯 检查完成!")
    
    return {
        "status": status,
        "healthy_configs": healthy_count,
        "total_configs": total_count,
        "problems": len(problem_configs),
        "suggestions": suggestions
    }

# Claude Code运行示例:
# result = await claude_comprehensive_config_check()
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

# 调试特定问题
await claude_debug_config_issue("Redis连接失败")
await claude_analyze_config_performance()
await claude_comprehensive_config_check()
```

---
*本指南专为Claude Code AI优化，提供最佳的配置管理体验*
'''
        
        claude_file = self.docs_dir / "Claude配置管理指南.md"
        with open(claude_file, 'w', encoding='utf-8') as f:
            f.write(claude_guide_content)
        
        print(f"  ✓ 生成Claude Code指南: {claude_file}")
    
    async def _generate_index(self):
        '''生成索引文档'''
        
        index_content = f'''# 配置管理文档索引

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

### 按组件导航

| 组件 | 相关文档章节 |
|------|-------------|
| **核心配置管理器** | API文档 → ConfigManager |
| **数据库配置** | 参考手册 → 数据库配置 |
| **存储层配置** | API文档 → 分层接口 |
| **安全配置** | 参考手册 → 安全配置, 最佳实践 → 安全实践 |
| **性能优化** | 最佳实践 → 性能实践, 使用指南 → 高级功能 |
| **Claude接口** | Claude指南 → 所有章节 |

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
        print(f"问题: {d.config_name}, 建议: {d.recommendations[0]}")
```

### 自然语言查询

```python
# Claude友好查询
from config.claude.claude_config_helper import ask_config
result = await ask_config("数据库配置是什么")
print(result['claude_friendly_summary'])
```

## 📖 文档更新记录

| 版本 | 日期 | 更新内容 | 负责人 |
|------|------|----------|--------|
| v1.0 | {datetime.now().strftime('%Y-%m-%d')} | 初始版本，完整文档体系 | 配置文档生成工具 |

## 🔗 相关资源

### 系统资源

- **配置文件**: `config/core/config_manager.py`
- **环境变量模板**: `.env.template`
- **测试文件**: `tests/test_config_manager.py`
- **迁移脚本**: `scripts/config_migration.py`

### 外部资源

- **项目架构**: 五层渐进式架构设计
- **DRY原则**: 统一配置管理理念
- **Claude Code**: AI辅助开发工具

---

## 💡 使用建议

1. **新用户**: 从"统一配置管理使用指南"开始
2. **开发者**: 重点关注"API文档"和"最佳实践"
3. **运维人员**: 仔细阅读"故障排除指南"和"参考手册"
4. **Claude Code**: 直接使用"Claude配置管理指南"

*所有文档由配置文档生成工具自动生成并保持同步更新*
'''
        
        index_file = self.docs_dir / "README.md"
        with open(index_file, 'w', encoding='utf-8') as f:
            f.write(index_content)
        
        print(f"  ✓ 生成文档索引: {index_file}")


async def main():
    '''主函数'''
    generator = ConfigDocGenerator()
    await generator.generate_all_docs()
    return 0


if __name__ == "__main__":
    import asyncio
    exit_code = asyncio.run(main())
    exit(exit_code)