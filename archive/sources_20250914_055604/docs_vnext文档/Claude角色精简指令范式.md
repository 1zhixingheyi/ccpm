> 本文已合并至 vNext：../../docs_vnext/70_报告存档/文档管理报告/Claude/Claude角色精简指令范式.md

<!--
File Version: v1.0
Created Date: 2025-08-29
Last Modified: 2025-08-29
Author: 量化交易系统开发团队
Purpose: Claude角色精简指令范式，可引用文件快速分发
Dependencies: CLAUDE.md, 并行开发指令.md, MODULE_REFACTOR_GUIDE.yaml
Status: Production Ready

Description:
    为每个Claude角色提供精简、标准化的工作指令范式，
    通过引用关键文档，快速明确任务和执行标准。

Change History:
- v1.0 (2025-08-29): 初始版本，基于MCP工具验证的精简指令
-->

# 🎯 Claude角色精简指令范式

## 📋 指令模板 (通用)

### **Claude-[XX] ([角色名称]) 工作指令**

#### 🔍 **第1步: MCP状态检查** (强制执行)
```bash
find "E:\AI\code_2\lianghua\lianghuakaifa_v2\[YOUR_LAYER]" -name "*.py" | wc -l
```
```python
LS(path="E:\AI\code_2\lianghua\lianghuakaifa_v2\[YOUR_LAYER]\[子模块]")
Glob(pattern="**[YOUR_LAYER]/**/*.py")  
Read(file_path="[YOUR_LAYER]/MODULE_REFACTOR_GUIDE.yaml", offset=[行号], limit=30)
```

#### 📊 **第2步: 标准汇报** (30分钟内)
- **实际文件数**: X个Python文件
- **预期文件数**: Y个文件 
- **完成度**: Z%
- **缺失文件**: [具体列表]

#### 🚀 **第3步: 继续开发** (P0优先)
**参考文档**: `[YOUR_LAYER]/MODULE_REFACTOR_GUIDE.md`
**开发规范**: [`CLAUDE.md`](CLAUDE.md) 第211-298行 "MCP工具文件完整性检查规范"
**并行协作**: [`并行开发指令.md`](并行开发指令.md) 第767-842行 "MCP工具强制使用指导"

---

## 🎯 存储层角色指令 (Claude-01~04, 21~24)

### Claude-01 (HOT Storage)
- **检查路径**: `L_STORAGE/hot_storage`
- **参考文档**: [`L_STORAGE/MODULE_REFACTOR_GUIDE.md`](L_STORAGE/MODULE_REFACTOR_GUIDE.md) 第30-54行
- **预期文件**: 19个
- **P0任务**: redis_service.py, cache_models.py, cache_interface.py

### Claude-02 (WARM Storage)  
- **检查路径**: `L_STORAGE/warm_storage`
- **参考文档**: [`L_STORAGE/MODULE_REFACTOR_GUIDE.md`](L_STORAGE/MODULE_REFACTOR_GUIDE.md) 第55-79行
- **预期文件**: 18个
- **P0任务**: clickhouse_service.py, analytics_models.py, analytics_interface.py

### Claude-03 (COOL Storage) 🚨
- **检查路径**: `L_STORAGE/cool_storage`
- **参考文档**: [`L_STORAGE/MODULE_REFACTOR_GUIDE.md`](L_STORAGE/MODULE_REFACTOR_GUIDE.md) 第102-134行
- **预期文件**: 26个
- **已知缺失**: user_models.py, migration_service.py, query_builder.py, 3个migration文件
- **P0任务**: 立即补充上述6个缺失文件

### Claude-04 (COLD Storage)
- **检查路径**: `L_STORAGE/cold_storage`  
- **参考文档**: [`L_STORAGE/MODULE_REFACTOR_GUIDE.md`](L_STORAGE/MODULE_REFACTOR_GUIDE.md) 第136-162行
- **预期文件**: 20个
- **P0任务**: minio_service.py, archive_manager.py, lifecycle_manager.py

### Claude-21 (Storage Router) ✅
- **检查路径**: `L_STORAGE/storage_router`
- **参考文档**: [`L_STORAGE/MODULE_REFACTOR_GUIDE.md`](L_STORAGE/MODULE_REFACTOR_GUIDE.md) 第164-195行
- **当前状态**: 24个文件已完成
- **P1任务**: 性能优化和监控集成

### Claude-22 (Storage Interfaces)
- **检查路径**: `L_STORAGE/exceptions/` (需创建)
- **参考文档**: [`L_STORAGE/MODULE_REFACTOR_GUIDE.md`](L_STORAGE/MODULE_REFACTOR_GUIDE.md) 第197-202行  
- **P0任务**: 创建3个异常文件 (storage_exceptions.py, interface_exceptions.py, routing_exceptions.py)

### Claude-23 (Storage Monitoring)
- **检查路径**: `L_STORAGE/monitoring/` (需创建)
- **参考文档**: [`L_STORAGE/MODULE_REFACTOR_GUIDE.md`](L_STORAGE/MODULE_REFACTOR_GUIDE.md) 第204-209行
- **P0任务**: 创建5个监控文件 (metrics_collector.py, performance_monitor.py等)

### Claude-24 (Storage Config & Ops)  
- **检查路径**: `L_STORAGE/scripts/` + `L_STORAGE/config/` (需创建)
- **参考文档**: [`L_STORAGE/MODULE_REFACTOR_GUIDE.md`](L_STORAGE/MODULE_REFACTOR_GUIDE.md) 第211-223行
- **P0任务**: 创建10个配置运维文件

---

## 🔌 业务层角色指令 (Claude-05~08)

### Claude-05 (ADAPTER Layer) 🔥
- **检查路径**: `L_ADAPTER`
- **参考文档**: [`L_ADAPTER/MODULE_REFACTOR_GUIDE.md`](L_ADAPTER/MODULE_REFACTOR_GUIDE.md)
- **当前状态**: 44个文件已存在 (~65%完成)
- **P0任务**: 补充Tushare、AKShare、QMT、CZSC核心适配器

### Claude-06 (SERVICE Layer) 🔥
- **检查路径**: `L_SERVICE`
- **参考文档**: [`L_SERVICE/MODULE_REFACTOR_GUIDE.md`](L_SERVICE/MODULE_REFACTOR_GUIDE.md)
- **当前状态**: 92个文件已存在 (~70%完成)
- **P0任务**: 补充market_data、trading、risk核心服务

### Claude-07 (GATEWAY Layer)
- **检查路径**: `L_GATEWAY`
- **参考文档**: [`L_GATEWAY/MODULE_REFACTOR_GUIDE.md`](L_GATEWAY/MODULE_REFACTOR_GUIDE.md) (如存在)
- **当前状态**: 27个文件已存在 (~60%完成)  
- **P1任务**: 认证服务、负载均衡、限流控制

### Claude-08 (UI Layer)
- **检查路径**: `L_UI`
- **当前状态**: 1个文件已存在 (~5%完成)
- **优先级**: P3 (暂缓，可通过API替代)

---

## 📋 快速执行命令

### 🚀 分发指令 (复制粘贴直接使用)

```markdown
**Claude-01**: 检查`hot_storage`，参考MODULE_REFACTOR_GUIDE.md第30-54行，补充redis核心服务
**Claude-02**: 检查`warm_storage`，参考MODULE_REFACTOR_GUIDE.md第55-79行，补充clickhouse核心服务  
**Claude-03**: 🚨检查`cool_storage`，参考MODULE_REFACTOR_GUIDE.md第102-134行，立即补充6个缺失文件
**Claude-04**: 检查`cold_storage`，参考MODULE_REFACTOR_GUIDE.md第136-162行，补充minio核心服务
**Claude-05**: 🔥检查`L_ADAPTER`，当前44个文件需补充至70个，优先Tushare/AKShare适配器
**Claude-06**: 🔥检查`L_SERVICE`，当前92个文件需补充至130个，优先market_data/trading服务  
**Claude-21**: ✅Storage Router已完成，转入性能优化
**Claude-22**: 创建`exceptions/`目录，补充3个异常文件
**Claude-23**: 创建`monitoring/`目录，补充5个监控文件
**Claude-24**: 创建`scripts/`+`config/`目录，补充10个运维文件
```

### ⚡ 一键验证命令 (所有角色通用)
```bash
# 文件统计
find "E:\AI\code_2\lianghua\lianghuakaifa_v2\[YOUR_LAYER]" -name "*.py" | wc -l

# 目录检查  
ls -la "E:\AI\code_2\lianghua\lianghuakaifa_v2\[YOUR_LAYER]"
```

---

## 📊 汇报模板 (标准化)

```markdown
## [Claude-XX] 工作状态汇报

**MCP验证结果**: X/Y个文件 (Z%完成)
**参考文档**: [具体章节]
**P0任务状态**: [进行中/已完成]  
**预计完成时间**: [具体时间]
**需要协作**: [如有]
```

---

## 🔗 关键文档索引

- **开发规范**: [`CLAUDE.md`](CLAUDE.md) - MCP工具检查规范 (第211-298行)
- **并行协作**: [`并行开发指令.md`](并行开发指令.md) - MCP强制指导 (第767-842行)
- **存储层详细**: [`L_STORAGE/MODULE_REFACTOR_GUIDE.md`](L_STORAGE/MODULE_REFACTOR_GUIDE.md)
- **服务层详细**: [`L_SERVICE/MODULE_REFACTOR_GUIDE.md`](L_SERVICE/MODULE_REFACTOR_GUIDE.md)  
- **适配器层详细**: [`L_ADAPTER/MODULE_REFACTOR_GUIDE.md`](L_ADAPTER/MODULE_REFACTOR_GUIDE.md)

---

**🚀 使用方法**: 复制对应角色的指令段落，直接分发给Claude实例执行
