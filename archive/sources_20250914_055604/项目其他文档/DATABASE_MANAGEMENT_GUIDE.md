> 本文已合并至 vNext：../../docs_vnext/01_架构/数据库/DATABASE_MANAGEMENT_GUIDE.md

# 🚀 数据库统一管理指南

## 📋 概览

本指南提供了lianghuakaifa_v2项目四层存储架构的完整管理方案。

### 🏗️ 四层存储架构

| 存储层 | 技术 | 地址 | 用途 | 响应时间目标 |
|--------|------|------|------|------------|
| **HOT层** | Redis | localhost:6379 | 实时缓存 | < 10ms |
| **WARM层** | ClickHouse | localhost:8123/9000 | 分析存储 | < 100ms |
| **COOL层** | MySQL | localhost:3306 | 关系存储 | < 500ms |
| **COLD层** | MinIO | localhost:9001/9002 | 对象存储 | < 2s |

---

## ⚡ 快速启动

### 1. 启动所有数据库服务
```batch
# Windows下运行
scripts\database_startup\all_databases_startup.bat
```

### 2. 验证服务状态
```batch
# 验证所有数据库连接
python scripts\database_startup\verify_all_databases.py
```

---

## 🔧 核心文件

### **唯一保留的管理文件**

#### 📍 `config/configuration_manager.py`
- **职责**: 统一配置管理中心
- **功能**: 提供所有数据库连接配置
- **用法**:
```python
from config.configuration_manager import (
    get_redis_config, 
    get_mysql_config, 
    get_clickhouse_config, 
    get_minio_config
)

redis_config = get_redis_config()
mysql_config = get_mysql_config()
```

#### 📍 `scripts/database_startup/all_databases_startup.bat`
- **职责**: 统一数据库启动脚本
- **功能**: 按顺序启动四层存储服务
- **特性**: 
  - 自动检测服务状态
  - 智能启动未运行服务
  - 详细状态报告

#### 📍 `scripts/database_startup/verify_all_databases.py`
- **职责**: 统一连接验证工具
- **功能**: 验证所有数据库连接可用性
- **输出**: 详细的健康检查报告

---

## 🗑️ 已删除的重复文件

以下文件已被删除，功能已整合到统一管理系统：

### 已清理的脚本文件：
- ❌ `scripts/database_auto_startup.py` → ✅ 使用 `all_databases_startup.bat`
- ❌ `scripts/quick_database_check.py` → ✅ 使用 `verify_all_databases.py`  
- ❌ `scripts/database/init_databases.py` → ✅ 使用统一配置管理器
- ❌ `scripts/check_clickhouse_databases.py` → ✅ 使用统一验证脚本
- ❌ `scripts/setup_clickhouse_database.py` → ✅ 使用ClickHouse服务类
- ❌ `scripts/cleanup_clickhouse_database.py` → ✅ 使用ClickHouse服务类
- ❌ `scripts/rename_clickhouse_database.py` → ✅ 使用ClickHouse服务类
- ❌ `scripts/database_startup/verify_all_databases_backup.py` → ✅ 已删除备份
- ❌ `scripts/database_startup/verify_databases_smart.py` → ✅ 功能整合

---

## 🔗 DataGrip连接配置

### HOT层 - Redis
```
数据源类型: Redis
主机: localhost
端口: 6379
密码: (空)
连接名称: HOT_Redis_lianghuakaifa
```

### COOL层 - MySQL
```
数据源类型: MySQL
主机: localhost
端口: 3306
用户名: root
密码: 860721
数据库: lianghua_mysql
JDBC URL: jdbc:mysql://localhost:3306/lianghua_mysql?useSSL=false&serverTimezone=UTC
连接名称: COOL_MySQL_lianghuakaifa
```

### WARM层 - ClickHouse ⚠️
```
数据源类型: ClickHouse
主机: localhost
HTTP端口: 8123
TCP端口: 9000  
用户名: default
密码: 860721
数据库: lianghua_clickhouse
JDBC URL: jdbc:clickhouse://localhost:8123/lianghua_clickhouse?user=default&password=860721
连接名称: WARM_ClickHouse_lianghuakaifa

✅ DataGrip连接: 正常 (已验证)
⚠️ Python代码连接: 待配置WSL网络访问
📊 表数量: 38张+ (完整表结构)

主要表包括:
- stock_basic (股票基本信息)
- daily_basic (每日基础数据)  
- trade_cal (交易日历)
- stock_company (公司信息)
- market_data (市场数据)
- 以及30+张其他业务表...
```

### COLD层 - MinIO
```
MinIO管理控制台:
URL: http://localhost:9002
Access Key: lianghua_minio
Secret Key: liuyan860721
存储桶: lianghua-minio
API端点: http://localhost:9001
```

---

## 🔍 故障排除

### 常见问题

#### 1. ClickHouse连接失败
```bash
# 检查WSL中ClickHouse状态
wsl --distribution Ubuntu-22.04 --exec sudo service clickhouse-server status

# 重启ClickHouse服务
wsl --distribution Ubuntu-22.04 --exec sudo service clickhouse-server restart
```

#### 2. Redis连接失败
```bash
# 检查Redis进程
tasklist | findstr redis

# 手动启动Redis
E:\Programs\DatabaseTools\Redis\redis-server.exe
```

#### 3. MySQL连接失败
```bash
# 检查MySQL服务
sc query MySQL80

# 启动MySQL服务
net start MySQL80
```

#### 4. MinIO连接失败
```bash
# 检查MinIO端口占用
netstat -an | findstr :9001

# 手动启动MinIO
cd E:\Database\databases\minio
E:\Programs\DatabaseTools\MinIO\minio.exe server . --address :9001 --console-address :9002
```

---

## 📊 服务监控

### 健康检查端点
- **Redis**: `redis-cli ping`
- **MySQL**: `mysql -h localhost -u root -p -e 'SELECT 1'`  
- **ClickHouse**: `curl http://localhost:8123`
- **MinIO**: `curl http://localhost:9001/minio/health/live`

### 管理界面
- **MinIO控制台**: http://localhost:9002
- **ClickHouse HTTP**: http://localhost:8123/play

---

## 🚀 开发集成

### 在代码中使用统一配置

```python
# ✅ 推荐方式 - 使用统一配置管理器
from config.configuration_manager import get_redis_config

redis_config = get_redis_config()
redis_client = redis.Redis(
    host=redis_config['host'],
    port=redis_config['port'],
    password=redis_config['password']
)

# ❌ 避免硬编码
redis_client = redis.Redis(host='localhost', port=6379)  # 不推荐
```

### 存储服务使用

```python
# ClickHouse服务
from L_STORAGE.warm_storage.services.clickhouse_service import ClickHouseService

async with ClickHouseService() as service:
    health = await service.health_check()
    data = await service.retrieve({"table": "market_data", "limit": 100})
```

---

## 📝 更新日志

### v1.0 (2025-09-09)
- ✅ 删除重复的数据库管理脚本 (9个文件)
- ✅ 统一所有数据库配置到 `configuration_manager.py`
- ✅ 恢复ClickHouse完整表结构 (8个表)
- ✅ 更新项目中所有硬编码配置引用
- ✅ 创建统一的启动和验证脚本
- ✅ 提供完整的DataGrip连接配置

---

## 🎯 最佳实践

1. **始终使用统一配置管理器**，避免硬编码连接参数
2. **使用统一启动脚本**，确保服务启动顺序正确
3. **定期运行验证脚本**，监控数据库健康状态  
4. **通过DataGrip管理数据库**，提高开发效率
5. **遵循四层存储设计**，根据数据特性选择合适存储层

---

**📋 维护者**: Claude-Sonnet4 数据库整理专家  
**📅 创建日期**: 2025-09-09  
**🔄 最后更新**: 2025-09-09
