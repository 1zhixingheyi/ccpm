> 本文已合并至 vNext：../../docs_vnext/01_架构/ClickHouse/CLICKHOUSE_CONFIGURATION_STATUS.md

# 🔍 ClickHouse配置状态报告

## 📊 当前状态

### ✅ **已确认工作的连接**
- **DataGrip连接**: `jdbc:clickhouse://localhost:8123/lianghua_clickhouse?user=default&password=860721`
- **表数量**: 38张+ (系统实例完整表结构)
- **默认数据库**: `lianghua_clickhouse`
- **认证方式**: `default/860721`

### ❌ **当前遇到的问题**
- **Python代码无法连接**: Windows应用无法访问WSL的ClickHouse (127.0.0.1:8123)
- **WSL网络隔离**: ClickHouse绑定127.0.0.1，仅WSL内部可访问
- **端口转发缺失**: Windows到WSL的8123/9000端口转发未配置

---

## 🔧 解决方案选项

### **方案A: 配置WSL端口转发** (推荐)
```powershell
# 在管理员PowerShell中执行
netsh interface portproxy add v4tov4 listenport=8123 listenaddress=0.0.0.0 connectport=8123 connectaddress=172.24.250.43
netsh interface portproxy add v4tov4 listenport=9000 listenaddress=0.0.0.0 connectport=9000 connectaddress=172.24.250.43

# 验证端口转发
netsh interface portproxy show all
```

### **方案B: 配置ClickHouse监听所有IP**
在WSL中执行：
```bash
# 备份原配置
sudo cp /etc/clickhouse-server/config.xml /etc/clickhouse-server/config.xml.backup

# 添加外部监听配置
sudo tee /etc/clickhouse-server/config.d/external-access.xml > /dev/null << 'EOF'
<yandex>
    <listen_host>0.0.0.0</listen_host>
    <listen_host>::</listen_host>
</yandex>
EOF

# 重启服务
sudo service clickhouse-server restart
```

---

## 📋 临时配置方案

### **当前DataGrip配置** (已验证可用)
```
数据源类型: ClickHouse
主机: localhost  
端口: 8123
用户名: default
密码: 860721
数据库: lianghua_clickhouse
JDBC URL: jdbc:clickhouse://localhost:8123/lianghua_clickhouse?user=default&password=860721
```

### **Python代码临时配置**
由于Python代码当前无法连接，建议暂时：

1. **使用DataGrip进行数据库管理**
2. **通过WSL命令行执行ClickHouse操作**
3. **待网络配置解决后恢复Python集成**

---

## 🗂️ ClickHouse表结构信息

根据你的描述，系统实例包含38张+表，包括：

### **核心业务表** (推测)
- `stock_basic` - 股票基本信息
- `daily_basic` - 每日基础数据  
- `trade_cal` - 交易日历
- `stock_company` - 公司信息
- `market_data` - 市场数据
- `financial_data` - 财务数据
- `technical_indicators` - 技术指标
- 等等...

### **系统表** (ClickHouse默认)
- `system.*` - 系统元数据表
- `information_schema.*` - 信息模式表
- 等等...

---

## ⚡ 快速验证命令

### **在WSL中验证**
```bash
# 连接测试
clickhouse-client --password=860721 --query="SELECT currentDatabase()"

# 查看所有表
clickhouse-client --password=860721 --query="SHOW TABLES"

# 查看表详情
clickhouse-client --password=860721 --query="SELECT name, engine, total_rows FROM system.tables WHERE database = 'lianghua_clickhouse' ORDER BY total_rows DESC"
```

### **在Windows中验证** (待解决网络问题后)
```python
from config.configuration_manager import get_clickhouse_config
from L_STORAGE.warm_storage.services.clickhouse_service import ClickHouseService

async with ClickHouseService() as service:
    health = await service.health_check()
    tables = await service.retrieve({"query": "SHOW TABLES"})
```

---

## 🎯 下一步行动

### **立即可做**
1. ✅ **继续使用DataGrip管理ClickHouse数据**
2. ✅ **通过WSL命令行执行复杂查询**
3. ✅ **项目其他三层存储保持正常使用**

### **网络配置解决后**
1. 🔄 **验证Python代码可正常连接**  
2. 🔄 **完整测试38张表的访问**
3. 🔄 **更新所有相关服务的ClickHouse集成**

---

## 📝 配置文件状态

### **configuration_manager.py**
```python
# 当前配置
"host": "localhost",  # DataGrip可用，Python不可用
"port": 8123,
"user": "default", 
"password": "860721",
"database": "lianghua_clickhouse"
```

### **建议配置** (网络问题解决后)
```python
# 解决方案A后的配置
"host": "localhost",  # 通过端口转发

# 或解决方案B后的配置  
"host": "172.24.250.43",  # 直接WSL IP
```

---

**📋 状态**: WSL ClickHouse系统实例运行正常，表结构完整(38张+)，DataGrip连接正常  
**⚠️ 待解决**: Windows到WSL的网络连接配置  
**📅 更新时间**: 2025-09-09  

---

**🎯 结论**: ClickHouse服务本身运行完全正常，表结构恢复完整。当前主要是网络访问配置问题，不影响DataGrip的正常使用。
