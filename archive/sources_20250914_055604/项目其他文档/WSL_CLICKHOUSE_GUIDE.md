> 本文已合并至 vNext：../../docs_vnext/01_架构/ClickHouse/WSL_CLICKHOUSE_GUIDE.md

# WSL ClickHouse 连接解决方案指南

## 概述

本指南详细说明了在 Windows + WSL2 环境中配置 ClickHouse 连接的完整解决方案，包括镜像网络配置和端口转发备用方案。

## 🎯 推荐方案总结

### 方案优先级
1. **WSL2镜像网络** (推荐) - 配置简单，性能最佳
2. **端口转发** (备用) - 兼容性最好，稳定可靠

### 连接协议优先级
1. **TCP协议** (clickhouse-driver) - 性能最佳，功能完整
2. **HTTP协议** (HTTP头认证) - 兼容性好，易调试

## 🔧 方案一：WSL2 镜像网络 (推荐)

### 配置步骤

1. **创建 WSL 配置文件**
   ```bash
   # 路径：C:\Users\<用户名>\.wslconfig
   [wsl2]
   networkingMode=mirrored
   localhostForwarding=true
   ```

2. **重启 WSL**
   ```powershell
   wsl --shutdown
   # 等待 10 秒，然后重新启动 WSL
   ```

3. **验证配置生效**
   ```bash
   # Windows 端测试
   curl http://127.0.0.1:8123/
   ```

### 适用条件
- ✅ Windows 11 或 Windows 10 (Build 22000+)
- ✅ WSL 2.5.10.0+
- ✅ ClickHouse 监听在 0.0.0.0 或 127.0.0.1

### 已知限制
- ⚠️ 某些 Python HTTP 库可能不兼容
- ⚠️ 网络栈重启后可能需要重新配置

## 🔧 方案二：端口转发 (备用)

### 自动配置脚本

使用项目提供的 PowerShell 脚本：

```powershell
# 以管理员身份运行 PowerShell
powershell -ExecutionPolicy Bypass -File scripts/windows/setup_wsl_clickhouse_portproxy.ps1
```

### 手动配置步骤

1. **获取 WSL IP 地址**
   ```bash
   wsl -- ip addr show eth0 | grep "inet "
   # 输出示例：inet 192.168.1.2/24
   ```

2. **设置端口转发规则**
   ```powershell
   # 以管理员身份运行
   netsh interface portproxy add v4tov4 listenport=8123 listenaddress=127.0.0.1 connectport=8123 connectaddress=192.168.1.2
   netsh interface portproxy add v4tov4 listenport=9000 listenaddress=127.0.0.1 connectport=9000 connectaddress=192.168.1.2
   ```

3. **验证端口转发**
   ```powershell
   Test-NetConnection -ComputerName 127.0.0.1 -Port 8123
   Test-NetConnection -ComputerName 127.0.0.1 -Port 9000
   ```

### 清理端口转发
```powershell
# 以管理员身份运行
netsh interface portproxy delete v4tov4 listenport=8123
netsh interface portproxy delete v4tov4 listenport=9000
```

## 📋 项目配置更新

### 环境变量配置

在项目的 `.env` 文件中：

```bash
# ClickHouse 连接配置
CLICKHOUSE_HOST=127.0.0.1
CLICKHOUSE_PORT=8123
CLICKHOUSE_TCP_PORT=9000
CLICKHOUSE_USER=default
CLICKHOUSE_PASSWORD=860721
CLICKHOUSE_DATABASE=lianghua_clickhouse

# 连接策略配置
CLICKHOUSE_PROTOCOL=tcp        # 默认使用 TCP (tcp/http)
CLICKHOUSE_AUTH_METHOD=basic   # 认证方式 (basic/headers)
CLICKHOUSE_USE_SSL=false       # 是否使用 SSL
```

### 代码配置示例

#### TCP 连接 (推荐)
```python
from clickhouse_driver import Client

client = Client(
    host='127.0.0.1',
    port=9000,
    user='default',
    password='860721',
    database='lianghua_clickhouse'
)

result = client.execute('SELECT 1')
print(result)  # [(1,)]
```

#### HTTP 连接 (备用)
```python
import requests

# 使用 HTTP 头认证
headers = {
    'X-ClickHouse-User': 'default',
    'X-ClickHouse-Key': '860721'
}

response = requests.post(
    'http://127.0.0.1:8123/?database=lianghua_clickhouse',
    data='SELECT 1',
    headers=headers
)

print(response.text)  # 1
```

## 🔍 故障排除

### 常见问题

1. **连接被拒绝 (Connection refused)**
   - 检查 ClickHouse 服务是否运行：`wsl -- sudo service clickhouse-server status`
   - 检查端口监听：`wsl -- ss -tlnp | grep 8123`
   - 验证网络配置：重启 WSL 或设置端口转发

2. **WSL IP 地址变化**
   - WSL 重启后 IP 可能变化，需要更新端口转发规则
   - 使用脚本自动检测和更新：`scripts/windows/setup_wsl_clickhouse_portproxy.ps1`

3. **Python HTTP 库连接失败**
   - 优先使用 TCP 连接 (clickhouse-driver)
   - HTTP 连接使用头认证而非基本认证
   - 禁用 SSL 验证：`ssl=False`

### 诊断命令

```bash
# 检查 WSL 服务状态
wsl -- sudo service clickhouse-server status

# 检查端口监听
wsl -- ss -tlnp | grep -E "(8123|9000)"

# 测试 Windows 端连接
powershell "Test-NetConnection -ComputerName 127.0.0.1 -Port 8123"
powershell "Test-NetConnection -ComputerName 127.0.0.1 -Port 9000"

# 测试 HTTP 连接
curl -X POST -d "SELECT 1" -H "X-ClickHouse-User: default" -H "X-ClickHouse-Key: 860721" "http://127.0.0.1:8123/?database=lianghua_clickhouse"
```

## 🚀 性能优化建议

### TCP vs HTTP 性能对比
- **TCP 连接**: 更低延迟，更高吞吐量，支持压缩
- **HTTP 连接**: 更好兼容性，更易调试，防火墙友好

### 推荐配置
```python
# 生产环境推荐配置
{
    "protocol": "tcp",
    "compression": True,
    "pool_size": 50,
    "connection_timeout": 10,
    "auth_method": "basic"
}
```

## 📝 维护和监控

### 定期检查项目
1. **WSL 网络状态**: 检查 IP 变化和服务状态
2. **端口转发规则**: 验证规则有效性
3. **连接性能**: 监控延迟和成功率

### 自动化脚本
- `scripts/windows/setup_wsl_clickhouse_portproxy.ps1` - 端口转发管理
- `scripts/database_startup/test_clickhouse_connection.py` - 连接测试

## 🔗 相关文档

- [WSL2 镜像网络官方文档](https://docs.microsoft.com/en-us/windows/wsl/)
- [ClickHouse 连接配置](https://clickhouse.com/docs/en/interfaces/http/)
- [项目配置管理文档](config/README.md)

---

**最后更新**: 2025-09-10  
**版本**: 1.0  
**维护者**: lianghuakaifa_v2 团队
