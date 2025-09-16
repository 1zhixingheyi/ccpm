> 本文已合并至 vNext：../../docs_vnext/01_架构/ClickHouse/ClickHouse部署架构与连接指南.md

# ClickHouse部署架构与连接指南

**更新时间**: 2025-09-10  
**部署环境**: WSL2 (Ubuntu-22.04) + Windows 11  
**ClickHouse版本**: 25.7.3.13

---

## 🏗️ 部署架构概述

### 服务部署位置
- **运行环境**: WSL2 (Ubuntu-22.04)
- **数据路径**: `/mnt/e/Database/databases/clickhouse`
- **配置路径**: `/etc/clickhouse-server/`
- **服务状态**: systemd管理，开机自启

### 网络配置
```xml
<!-- /etc/clickhouse-server/config.d/listen.xml -->
<clickhouse>
  <listen_host>0.0.0.0</listen_host>  <!-- 监听所有网络接口 -->
</clickhouse>
```

**实际监听状态**:
```
tcp   LISTEN 0.0.0.0:8123  (HTTP协议)
tcp   LISTEN 0.0.0.0:9000  (TCP原生协议)
```

### 用户认证配置
```xml
<!-- /etc/clickhouse-server/users.d/default-password.xml -->
<clickhouse>
    <users>
        <default>
            <password remove='1' />
            <password_sha256_hex>cdecf601ebb5af2cebf3f325fefd29eda92c242a945fd29e35fc6225e02205f6</password_sha256_hex>
        </default>
    </users>
</clickhouse>
```
- **用户名**: `default`
- **密码**: `860721`
- **密码哈希**: SHA256格式

---

## 🔗 连接方式详解

### ✅ 方案1：镜像网络连接 (推荐)

**适用场景**: Windows 11 + 新版WSL2，镜像网络特性启用

**HTTP连接** (8123端口):
```bash
# Windows命令行
curl -u "default:860721" "http://127.0.0.1:8123/" -d "SELECT version()"
# 返回: 25.7.3.13

# Python连接示例
import requests
response = requests.post(
    'http://127.0.0.1:8123/',
    auth=('default', '860721'),
    data='SELECT version()'
)
print(response.text)  # 25.7.3.13
```

**TCP连接** (9000端口):
```bash
# 在WSL2中使用客户端
wsl clickhouse-client --host 127.0.0.1 --port 9000 --user default --password 860721 --query 'SELECT version()'

# Python连接示例 (需安装 clickhouse-driver)
from clickhouse_driver import Client
client = Client('127.0.0.1', user='default', password='860721')
result = client.execute('SELECT version()')
print(result[0][0])  # 25.7.3.13
```

**优势**:
- ✅ 无需额外配置
- ✅ 性能最佳（直接网络访问）
- ✅ 自动处理WSL2 IP变化
- ✅ 支持HTTP和TCP双协议

### ⚠️ 方案2：端口转发连接 (备用方案)

**适用场景**: 镜像网络不可用或需要显式端口映射

**配置步骤**:
1. 以管理员权限运行PowerShell
2. 执行端口转发脚本:
```powershell
powershell -ExecutionPolicy Bypass -File scripts/windows/setup_wsl_clickhouse_portproxy.ps1
```

**脚本功能**:
- 自动检测WSL2 IP地址 (当前: 192.168.1.2)
- 配置端口转发规则:
  - `127.0.0.1:8123 → 192.168.1.2:8123`
  - `127.0.0.1:9000 → 192.168.1.2:9000`
- 验证连接可用性

**手动配置** (需管理员权限):
```powershell
# 获取WSL2 IP
$wslIp = (wsl hostname -I).Split()[0]
Write-Host "WSL IP: $wslIp"

# 配置端口转发
netsh interface portproxy add v4tov4 listenaddress=127.0.0.1 listenport=8123 connectaddress=$wslIp connectport=8123
netsh interface portproxy add v4tov4 listenaddress=127.0.0.1 listenport=9000 connectaddress=$wslIp connectport=9000

# 查看配置
netsh interface portproxy show v4tov4
```

### ❌ 错误连接方式

**错误1: 无认证信息**
```bash
# ❌ 错误
curl "http://127.0.0.1:8123/" -d "SELECT version()"
# 结果: Code: 194. DB::Exception: default: Authentication failed

# ✅ 正确
curl -u "default:860721" "http://127.0.0.1:8123/" -d "SELECT version()"
```

**错误2: 直接连接WSL2内部IP**
```bash
# ❌ 错误 (网络隔离)
curl -u "default:860721" "http://192.168.1.2:8123/" -d "SELECT version()"
# 结果: 连接超时

# ✅ 正确 (使用镜像网络)
curl -u "default:860721" "http://127.0.0.1:8123/" -d "SELECT version()"
```

**错误3: 混用HTTP和TCP端口**
```bash
# ❌ 错误 (TCP端口用于HTTP请求)
curl -u "default:860721" "http://127.0.0.1:9000/" -d "SELECT version()"
# 结果: 协议错误

# ✅ 正确
curl -u "default:860721" "http://127.0.0.1:8123/" -d "SELECT version()"  # HTTP
wsl clickhouse-client --host 127.0.0.1 --port 9000 --user default --password 860721  # TCP
```

---

## 🛠️ 运维操作

### 服务管理
```bash
# 在WSL2中执行
sudo systemctl status clickhouse-server    # 查看状态
sudo systemctl start clickhouse-server     # 启动服务
sudo systemctl stop clickhouse-server      # 停止服务
sudo systemctl restart clickhouse-server   # 重启服务
```

### 连接测试
```bash
# HTTP连接测试
curl -s -u "default:860721" "http://127.0.0.1:8123/" -d "SELECT 'HTTP_OK'"

# TCP连接测试  
wsl clickhouse-client --host 127.0.0.1 --port 9000 --user default --password 860721 --query "SELECT 'TCP_OK'"

# 端口连通性测试
powershell "Test-NetConnection -ComputerName 127.0.0.1 -Port 8123"
powershell "Test-NetConnection -ComputerName 127.0.0.1 -Port 9000"
```

### 日志查看
```bash
# WSL2中查看日志
sudo tail -f /var/log/clickhouse-server/clickhouse-server.log
sudo tail -f /var/log/clickhouse-server/clickhouse-server.err.log
```

---

## 📊 性能优化配置

### 连接池配置 (.env)
```bash
CLICKHOUSE_HOST=127.0.0.1
CLICKHOUSE_PORT=8123
CLICKHOUSE_TCP_PORT=9000
CLICKHOUSE_PROTOCOL=tcp
CLICKHOUSE_USER=default
CLICKHOUSE_PASSWORD=860721
CLICKHOUSE_DATABASE=lianghua_clickhouse
CLICKHOUSE_POOL_SIZE=50
CLICKHOUSE_CONNECTION_TIMEOUT=10
CLICKHOUSE_SEND_RECEIVE_TIMEOUT=60
CLICKHOUSE_COMPRESSION=true
```

### 推荐连接参数
- **协议选择**: TCP协议性能优于HTTP
- **连接池**: 50个连接适合中等负载
- **超时设置**: 连接10秒，发送接收60秒
- **压缩**: 启用压缩减少网络传输

---

## 🔧 故障排除

### 常见问题

**问题1: 认证失败**
```
症状: Authentication failed: password is incorrect
解决: 确保使用正确的用户名密码 (default/860721)
```

**问题2: 连接超时**
```
症状: 连接127.0.0.1超时
检查: 1) ClickHouse服务是否运行
      2) WSL2是否正常启动
      3) 镜像网络是否启用
解决: sudo systemctl restart clickhouse-server
```

**问题3: 端口转发失败**
```
症状: 端口转发配置后仍无法连接
检查: 1) 是否使用管理员权限
      2) WSL2 IP是否变化
      3) 防火墙是否阻止
解决: 重新运行端口转发脚本
```

### 网络诊断命令
```bash
# 检查WSL2服务状态
wsl sudo systemctl status clickhouse-server

# 检查端口监听
wsl ss -tuln | grep -E ":(8123|9000)"

# 检查WSL2 IP
wsl hostname -I

# 检查Windows端口转发
netsh interface portproxy show v4tov4

# 测试连通性
Test-NetConnection -ComputerName 127.0.0.1 -Port 8123
```

---

## 📋 项目集成示例

### Python集成 (推荐)
```python
# requirements.txt
clickhouse-driver==0.2.6

# config/clickhouse_config.py
from clickhouse_driver import Client

def get_clickhouse_client():
    return Client(
        host='127.0.0.1',
        port=9000,  # TCP端口
        user='default',
        password='860721',
        database='lianghua_clickhouse',
        compression=True
    )

# 使用示例
client = get_clickhouse_client()
result = client.execute('SELECT version()')
print(f"ClickHouse版本: {result[0][0]}")
```

### HTTP API集成
```python
import requests

def clickhouse_query(sql):
    response = requests.post(
        'http://127.0.0.1:8123/',
        auth=('default', '860721'),
        data=sql,
        params={'database': 'lianghua_clickhouse'}
    )
    return response.text.strip()

# 使用示例
version = clickhouse_query('SELECT version()')
print(f"ClickHouse版本: {version}")
```

---

**总结**: ClickHouse在WSL2中部署，通过Windows 11镜像网络实现最佳性能连接。端口转发作为备用方案确保连接稳定性。正确配置认证信息和连接参数是关键要素。
