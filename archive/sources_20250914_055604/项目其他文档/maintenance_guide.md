> 本文已合并至 vNext：../../docs_vnext/70_报告存档/文档管理报告/Misc/maintenance_guide.md

# MCP知识管理系统维护操作指南

> **维护理念**: 预防胜于治疗，自动化胜于手动操作

## 🎯 维护概览

### 维护层次
```yaml
日常维护 (每日):
  - 系统健康检查
  - 使用情况记录
  - 异常监控

周度维护 (每周):
  - 数据备份
  - 性能分析
  - 清理优化

月度维护 (每月):
  - 深度系统检查
  - 配置优化
  - 容量规划

季度维护 (每季):
  - 系统架构评估
  - 技术栈升级
  - 长期规划调整
```

## 🤖 自动化维护

### 1. 健康监控脚本
**脚本位置**: `knowledge_management/scripts/mcp_health_monitor.py`

```bash
# 每日自动健康检查
python scripts/mcp_health_monitor.py

# 设置定时任务 (Windows)
# 在任务计划程序中设置每日上午9点执行
schtasks /create /tn "MCP健康检查" /tr "python E:\AI\code_2\lianghua\lianghuakaifa_v2\knowledge_management\scripts\mcp_health_monitor.py" /sc daily /st 09:00
```

**检查内容**:
- Neo4j数据库连接状态
- MCP服务器配置完整性
- 系统资源使用情况
- Memory目录使用状况
- 知识同步状态

### 2. 定期维护脚本
**脚本位置**: `knowledge_management/scripts/maintain_knowledge_system.py`

```bash
# 每周完整维护
python scripts/maintain_knowledge_system.py

# 设置周度定时任务
schtasks /create /tn "MCP系统维护" /tr "python E:\AI\code_2\lianghua\lianghuakaifa_v2\knowledge_management\scripts\maintain_knowledge_system.py" /sc weekly /d SUN /st 02:00
```

**维护内容**:
- 清理旧日志文件 (7天前)
- 创建完整数据备份
- 清理旧备份文件 (30天前)
- Neo4j数据库优化
- MCP Memory目录清理

### 3. 协调管理脚本
**脚本位置**: `knowledge_management/scripts/mcp_coordinator.py`

```bash
# 按需协调执行
python scripts/mcp_coordinator.py --check-conflicts
python scripts/mcp_coordinator.py --optimize-resources
```

## 📊 监控指标

### 系统健康指标
```yaml
关键指标:
  Neo4j连接状态: 正常/异常
  CPU使用率: < 80%
  内存使用率: < 85%
  磁盘使用率: < 90%

MCP状态:
  活跃目录数: 8/8
  空置目录数: 0
  配置错误数: 0

数据质量:
  孤立节点数: < 100
  错误日志率: < 10%
  备份完整性: 100%
```

### 性能基准
```yaml
响应时间基准:
  Neo4j查询: < 1s
  文件搜索: < 2s
  MCP调用: < 5s

存储基准:
  日志增长: < 100MB/周
  备份大小: < 500MB
  Memory使用: < 1GB
```

## 🛠️ 手动维护任务

### 每日检查清单
```bash
# 1. 快速健康检查
python scripts/mcp_health_monitor.py

# 2. 查看最新报告
ls -la knowledge_management/reports/ | tail -3

# 3. 检查系统日志
tail -20 knowledge_management/logs/mcp_health.log

# 4. 验证Neo4j连接
python -c "
from neo4j import GraphDatabase
driver = GraphDatabase.driver('bolt://localhost:7687', auth=('neo4j', 'liuyan860721'))
with driver.session(database='lianghuakaifa') as session:
    result = session.run('RETURN count(*) as nodes')
    print(f'Neo4j节点数: {result.single()[\"nodes\"]}')
driver.close()
"
```

### 每周深度维护
```bash
# 1. 执行完整维护
python scripts/maintain_knowledge_system.py

# 2. 检查备份完整性
python -c "
import zipfile
from pathlib import Path
backup_dir = Path('knowledge_management/backups')
latest_backup = max(backup_dir.glob('knowledge_backup_*.zip'))
with zipfile.ZipFile(latest_backup) as zf:
    print(f'备份文件: {latest_backup.name}')
    print(f'包含文件: {len(zf.namelist())}个')
"

# 3. 性能分析
python scripts/analyze_system_performance.py

# 4. 清理临时文件
find "E:/AI/mcp/Memory/unified/temp" -type f -mtime +1 -delete
```

### 每月系统检查
```bash
# 1. 系统配置审计
python scripts/audit_system_config.py

# 2. 容量使用分析
du -sh knowledge_management/* | sort -hr

# 3. Neo4j性能优化
python -c "
from neo4j import GraphDatabase
driver = GraphDatabase.driver('bolt://localhost:7687', auth=('neo4j', 'liuyan860721'))
with driver.session(database='lianghuakaifa') as session:
    # 优化查询计划缓存
    session.run('CALL db.clearQueryCaches()')
    # 更新统计信息
    session.run('CALL db.stats.retrieve(\"GRAPH COUNTS\")')
driver.close()
print('Neo4j性能优化完成')
"

# 4. 配置文件备份
cp "C:/Users/liuyan/.claude.json" "knowledge_management/backups/claude_config_$(date +%Y%m%d).json"
```

## 🚨 故障排查

### 常见问题诊断

#### 问题1: Neo4j连接失败
**症状**: 健康检查报告显示Neo4j异常
**诊断步骤**:
```bash
# 1. 检查Neo4j服务状态
sc query neo4j

# 2. 检查端口占用
netstat -an | findstr 7687

# 3. 测试连接
python -c "
from neo4j import GraphDatabase
try:
    driver = GraphDatabase.driver('bolt://localhost:7687', auth=('neo4j', 'liuyan860721'))
    with driver.session() as session:
        session.run('RETURN 1')
    print('连接正常')
except Exception as e:
    print(f'连接失败: {e}')
"
```

**解决方案**:
1. 重启Neo4j服务: `net restart neo4j`
2. 检查密码: 确认密码为 `liuyan860721`
3. 检查防火墙设置
4. 重新安装Neo4j (最后手段)

#### 问题2: MCP Memory目录空间不足
**症状**: 磁盘使用率过高，Memory目录增长异常
**诊断步骤**:
```bash
# 1. 检查各目录大小
du -sh "E:/AI/mcp/Memory/unified"/*

# 2. 找到大文件
find "E:/AI/mcp/Memory/unified" -type f -size +10M

# 3. 检查日志文件
ls -la knowledge_management/logs/*.log
```

**解决方案**:
1. 运行清理脚本: `python scripts/maintain_knowledge_system.py`
2. 手动删除大文件: 确认后删除不需要的大文件
3. 调整备份策略: 减少备份保留时间

#### 问题3: MCP配置错误
**症状**: Claude Code无法使用MCP功能
**诊断步骤**:
```bash
# 1. 验证配置文件格式
python -c "
import json
with open('C:/Users/liuyan/.claude.json') as f:
    config = json.load(f)
print('配置文件格式正确')
print(f'MCP服务器数量: {len(config.get(\"mcpServers\", {}))}')
"

# 2. 检查路径有效性
python -c "
from pathlib import Path
memory_path = Path('E:/AI/mcp/Memory/unified')
print(f'Memory目录存在: {memory_path.exists()}')
print(f'子目录数量: {len(list(memory_path.iterdir()))}')
"
```

**解决方案**:
1. 重新生成配置: 运行配置优化脚本
2. 检查路径: 确认所有路径存在且可访问
3. 重启Claude Code

### 性能问题排查

#### 查询性能慢
```bash
# 1. 检查Neo4j查询性能
python -c "
import time
from neo4j import GraphDatabase
driver = GraphDatabase.driver('bolt://localhost:7687', auth=('neo4j', 'liuyan860721'))
with driver.session(database='lianghuakaifa') as session:
    start = time.time()
    result = session.run('MATCH (n) RETURN count(n)')
    end = time.time()
    print(f'查询耗时: {end-start:.2f}秒')
driver.close()
"

# 2. 检查索引状态
python -c "
from neo4j import GraphDatabase
driver = GraphDatabase.driver('bolt://localhost:7687', auth=('neo4j', 'liuyan860721'))
with driver.session(database='lianghuakaifa') as session:
    result = session.run('SHOW INDEXES')
    for record in result:
        print(record)
driver.close()
"
```

#### 内存使用异常
```bash
# 1. 检查内存占用
python -c "
import psutil
memory = psutil.virtual_memory()
print(f'内存使用率: {memory.percent}%')
print(f'可用内存: {memory.available // 1024**2}MB')
"

# 2. 检查进程内存
tasklist | findstr python
tasklist | findstr neo4j
```

## 📋 维护检查表

### 日常维护 ✅
- [ ] 运行健康监控脚本
- [ ] 查看系统资源使用情况
- [ ] 检查错误日志
- [ ] 验证Neo4j连接

### 周度维护 ✅
- [ ] 运行完整维护脚本
- [ ] 检查备份完整性
- [ ] 清理临时文件
- [ ] 分析性能报告

### 月度维护 ✅
- [ ] 系统配置审计
- [ ] 容量规划评估
- [ ] Neo4j性能优化
- [ ] 配置文件备份

### 季度维护 ✅
- [ ] 架构评估和优化
- [ ] 技术栈更新评估
- [ ] 长期存储策略调整
- [ ] 灾难恢复演练

## 🛡️ 备份与恢复

### 备份策略
```yaml
自动备份:
  频率: 每周日凌晨2点
  保留期: 30天
  内容: 配置文件、知识库、脚本、活跃MCP数据

手动备份:
  时机: 重大变更前
  内容: 完整系统状态
  存储: 本地 + 云端双重保护
```

### 恢复流程
```bash
# 1. 系统状态恢复
python scripts/restore_from_backup.py --backup-file knowledge_backup_20250101.zip

# 2. Neo4j数据恢复
# (需要停止Neo4j服务)
neo4j-admin restore --from=backup_path --database=lianghuakaifa

# 3. 配置文件恢复
cp backups/claude_config_backup.json "C:/Users/liuyan/.claude.json"

# 4. 验证恢复结果
python scripts/verify_system_integrity.py
```

## 📞 技术支持

### 获取帮助
1. **查看日志**: `knowledge_management/logs/` 目录
2. **运行诊断**: `python scripts/system_diagnostics.py`
3. **配置验证**: `python scripts/validate_config.py`
4. **社区支持**: Claude Code GitHub Issues

### 紧急联系
```yaml
紧急情况处理:
  数据丢失: 立即停止系统，从最近备份恢复
  性能严重下降: 运行性能诊断，清理临时文件
  配置损坏: 从备份恢复配置文件
  Neo4j故障: 重启服务，必要时重建数据库
```

---

**记住**: 良好的维护习惯是系统稳定运行的关键。定期维护可以避免大部分问题的发生。

## 📚 相关文档

- [快速入门指南](./quick_start_guide.md)
- [Neo4j导入指南](./neo4j_import_guide.md)
- [最佳实践指导](./best_practices.md)
