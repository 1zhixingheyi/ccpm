> 本文已合并至 vNext：../../docs_vnext/00_总览/附录/README_2.md

<!--
File Version: v1.0
Created Date: 2025-08-27
Last Modified: 2025-08-27
Author: 量化交易系统开发团队
Purpose: 数据源API文档统一导航中心
Dependencies: 三大数据源API文档体系
Status: Production Ready

Description: 统一管理AKShare、Tushare、迅投XtQuant三大数据源的完整API文档

Change History:
- v1.0 (2025-08-27): 初始版本，整合三大数据源API文档体系
-->

# 数据源API文档统一导航中心

## 📋 文档概览

**文档版本**: v1.0  
**更新时间**: 2025-08-27  
**覆盖数据源**: 3个主要数据源  
**API接口总数**: 1,300+ 个接口  
**文档状态**: 生产就绪 (Production Ready)

---

## 🎯 三大数据源API体系

### 📊 数据源统计总览

| 数据源 | API数量 | 主要用途 | 文档状态 | 快速访问 |
|--------|---------|----------|----------|----------|
| **AKShare** | 971个 | 免费金融数据、实时行情 | ✅ 完整JSON文档 | [🚀 AKShare接口](akshare数据接口/) |
| **Tushare Pro** | 307个 | 专业金融数据、历史数据 | ✅ 完整交互式文档 | [🚀 Tushare接口](tushare数据接口/) |
| **迅投XtQuant** | 22个 | 实盘交易、QMT集成 | ✅ 完整API参考 | [🚀 XtQuant接口](迅投API文档/) |

---

## 🚀 快速导航

### 🔍 按使用场景选择

#### 📈 实时数据获取
- **推荐**: [AKShare实时行情API](akshare数据接口/README.md#实时数据)
- **备选**: [XtQuant实时数据API](迅投API文档/README.md#实时行情)
- **用途**: 股价监控、实时分析、盘中决策

#### 📚 历史数据下载
- **推荐**: [Tushare历史数据API](tushare数据接口/README.md)
- **补充**: [AKShare历史数据API](akshare数据接口/README.md#历史数据)
- **用途**: 回测分析、策略开发、数据建模

#### 💰 实盘交易执行
- **唯一选择**: [XtQuant交易API](迅投API文档/README.md)
- **集成**: QMT客户端 + 国金证券账户
- **用途**: 订单执行、仓位管理、实盘交易

---

## 📁 目录结构详细说明

### 1️⃣ AKShare数据接口目录
**路径**: [`akshare数据接口/`](akshare数据接口/)

```
akshare数据接口/
├── README.md                          # AKShare专用使用指南
├── AKShare_LLM_Reference.json         # 971个API的LLM优化参考文档
└── akshare_apis_from_docs.json        # 原始API文档数据
```

**特色功能**:
- 🆓 **免费使用**: 无需付费，开箱即用
- 🔄 **实时更新**: 支持实时行情、资金流向
- 📊 **数据丰富**: 股票、期货、基金、宏观数据全覆盖
- 🤖 **AI优化**: 专为大模型查询优化的文档格式

### 2️⃣ Tushare数据接口目录 ⭐
**路径**: [`tushare数据接口/`](tushare数据接口/)

```
tushare数据接口/
├── README.md                          # 完整使用指南 (已完善)
├── tushare_apis_summary.json          # 307个API精简索引
├── tushare_apis_full.json             # 完整API详细文档
├── interface_index.json               # 接口快速查找索引
├── Tushare_API_Guide.ipynb            # 交互式入门指南 ⭐
└── Tushare_Complete_API_Docs.ipynb    # 完整API文档 ⭐
```

**特色功能**:
- 📚 **专业数据**: 高质量的专业金融数据
- 🎓 **交互式学习**: Jupyter Notebook格式的完整教程
- 🔍 **智能索引**: 多维度查找和筛选系统
- ⚡ **高效集成**: 与智能下载器完美匹配

### 3️⃣ 迅投API文档目录
**路径**: [`迅投API文档/`](迅投API文档/)

```
迅投API文档/
├── README.md                          # 迅投专用使用指南
├── XtQuant_Final_Reference.json       # 完整API参考手册
├── XtQuant_Focused_Reference.json     # 核心功能精选
└── XtQuant_Ultimate_Reference.json    # 终极参考文档
```

**特色功能**:
- 🏦 **实盘就绪**: 支持真实交易执行
- 🔗 **QMT集成**: 与QMT客户端无缝对接
- ⚡ **低延迟**: 毫秒级订单执行
- 🛡️ **风险控制**: 内置风控和合规检查

---

## 🔗 与智能下载系统集成

### 系统架构关联

本API文档体系与 [智能下载系统数据处理能力报告](../09_智能下载系统数据处理能力状态报告.md) 形成完整的数据获取闭环：

```
📊 数据源API文档 ──→ 智能下载引擎 ──→ 四层存储架构
     ↓                    ↓                ↓
  API接口规范        自动化调用        数据持久化
     ↓                    ↓                ↓
 971+307+22=1300    8大引擎架构     HOT/WARM/COOL/COLD
```

### 引擎映射关系

| 智能下载引擎 | 对应API文档 | 处理能力 | 主要用途 |
|--------------|-------------|----------|----------|
| **AKShareEngine** | [AKShare接口文档](akshare数据接口/) | 300 QPS | 实时行情、免费数据 |
| **TushareEngine** | [Tushare接口文档](tushare数据接口/) | 500 QPS | 历史数据、专业分析 |
| **QMTEngine** | [XtQuant接口文档](迅投API文档/) | 5K QPS | 实盘交易、高频数据 |

---

## 💡 使用建议

### 🆕 新手入门路径
1. **第一步**: 阅读 [Tushare_API_Guide.ipynb](tushare数据接口/Tushare_API_Guide.ipynb) 了解基本概念
2. **第二步**: 浏览 [AKShare接口文档](akshare数据接口/README.md) 熟悉免费数据源
3. **第三步**: 查看 [XtQuant交易文档](迅投API文档/README.md) 了解实盘交易

### 🔧 开发者最佳实践
1. **API选择**: 优先使用免费AKShare，付费数据用Tushare，实盘交易用XtQuant
2. **配额管理**: Tushare有日调用限制，需要合理规划API使用
3. **数据验证**: 关键数据应交叉验证多个数据源
4. **缓存策略**: 配合四层存储架构，避免重复调用

### 🎯 按业务场景选择

#### 📊 量化研究 (Research)
- **主力**: Tushare Pro (历史数据分析)
- **辅助**: AKShare (实时数据补充)
- **工具**: Jupyter Notebook交互式分析

#### 🤖 策略开发 (Strategy Development)
- **回测数据**: Tushare Pro + AKShare
- **实时验证**: AKShare实时行情
- **性能测试**: XtQuant模拟环境

#### 💰 实盘交易 (Live Trading)
- **核心**: XtQuant交易API
- **监控**: AKShare实时行情
- **分析**: Tushare基本面数据

---

## 📖 相关文档链接

### 🏗️ 系统架构相关
- [智能下载系统数据处理能力报告](../09_智能下载系统数据处理能力状态报告.md)
- [DATA模块核心功能文档](../02_核心功能.md)
- [四层存储架构设计](../../00_架构层/09_四层存储架构设计.md)

### 🔧 技术实现相关
- [数据获取引擎代码](../../../../quant_system/DATA/intelligent_downloaders/engines/)
- [配置管理系统](../../../../quant_system/config/schemas/)
- [API调用统一接口](../../../../quant_system/DATA/providers/)

### 📊 监控运维相关
- [数据质量监控](../07_数据质量控制.md)
- [系统性能监控](../../07_MONITORING_模块专用规范/)
- [实时状态检查](../../../../scripts/data/)

---

## 🚨 重要提醒

### ⚠️ 数据合规要求
- **真实数据**: 严禁使用虚假或模拟数据
- **API限制**: 遵守各数据源的调用频次限制
- **商业用途**: 注意数据源的商业使用条款

### 🔒 安全注意事项
- **API密钥**: 安全存储Tushare Token和QMT账户信息
- **网络安全**: 使用HTTPS协议，避免明文传输
- **访问控制**: 限制API访问权限，记录调用日志

### 📈 性能优化建议
- **批量获取**: 优先使用批量API减少网络开销
- **智能缓存**: 结合四层存储，避免重复请求
- **并发控制**: 合理设置并发数，避免触发限流

---

*本文档是DATA模块数据源API体系的统一入口，与三层DRY模块化规范完全兼容。*
