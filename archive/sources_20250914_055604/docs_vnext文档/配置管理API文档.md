> 本文已合并至 vNext：../../docs_vnext/70_报告存档/文档管理报告/Misc/配置管理API文档.md

# 配置管理API文档

**文档版本**: v1.0  
**生成时间**: 2025-09-01 00:34:47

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

