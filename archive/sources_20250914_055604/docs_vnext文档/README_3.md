> 本文已合并至 vNext：../../docs_vnext/00_总览/附录/README_3.md

<!--
File Version: v1.0
Created Date: 2025-08-27
Last Modified: 2025-08-27
Author: 量化交易系统开发团队
Purpose: AKShare数据接口专用文档说明
Dependencies: AKShare Python库
Status: Production Ready

Description: AKShare金融数据接口的完整使用指南和API文档说明

Change History:
- v1.0 (2025-08-27): 初始版本，基于AKShare_LLM_Reference.json创建
-->

# AKShare数据接口专用文档

## 📋 接口概览

**数据源**: AKShare (开源金融数据接口)  
**API数量**: 971个接口  
**数据版本**: 2024.08  
**使用成本**: 🆓 完全免费  
**更新状态**: ✅ 生产就绪

---

## 🎯 核心特色

### ✨ 主要优势
- 🆓 **完全免费**: 无需注册，无调用限制
- 🌍 **数据丰富**: 覆盖股票、期货、基金、宏观等13大类数据
- 🔄 **实时更新**: 支持实时行情和Tick数据
- 🐍 **Python原生**: 简单的`pip install akshare`即可使用
- 📊 **数据质量**: 来源权威，数据稳定可靠

### 📊 数据分类体系

| 数据类别 | 接口数量 | 主要用途 | 更新频率 | 推荐指数 |
|---------|---------|----------|----------|----------|
| **股票数据** | ~300个 | 实时行情、历史K线、资金流向 | 实时 | ⭐⭐⭐⭐⭐ |
| **指数数据** | ~80个 | 各类指数行情、成分股 | 实时 | ⭐⭐⭐⭐ |
| **基金数据** | ~120个 | 基金净值、持仓、排名 | 日更 | ⭐⭐⭐⭐ |
| **期货数据** | ~100个 | 期货行情、持仓数据 | 实时 | ⭐⭐⭐ |
| **宏观数据** | ~150个 | 经济指标、央行数据 | 月更/季更 | ⭐⭐⭐⭐ |
| **其他数据** | ~221个 | 新闻、研报、特色数据 | 实时/日更 | ⭐⭐⭐ |

---

## 📁 文档文件说明

### 🔥 主要文件

#### 1. `AKShare_LLM_Reference.json` - **推荐查看** ⭐
**文件特色**:
- 🤖 **AI优化格式**: 专为大模型查询优化的JSON结构
- 🔍 **多维查询**: 支持按分类、函数名、关键词查询
- 📋 **完整信息**: 每个API包含完整的参数、返回值、示例代码

**查询方式**:
```python
# 按分类查找
apis_by_category["股票数据"]

# 按函数名查找
apis_by_function["ak.stock_zh_a_hist"]

# 关键词搜索
search_index中查找包含"实时"的API
```

#### 2. `akshare_apis_from_docs.json` - 原始文档数据
- 📚 从AKShare官方文档直接提取的原始API信息
- 🔧 开发者调试和验证时的参考数据源

---

## 🚀 快速上手指南

### 🛠️ 安装配置

```bash
# 安装AKShare
pip install akshare

# 升级到最新版本
pip install akshare --upgrade
```

### 📊 基础使用示例

#### 获取实时股票行情
```python
import akshare as ak

# 获取A股实时行情
df = ak.stock_zh_a_spot_em()
print(df.head())

# 获取特定股票实时数据
df = ak.stock_zh_a_hist(symbol="000001", period="daily", start_date="20240101")
print(df.tail())
```

#### 获取资金流向数据
```python
# 个股资金流向排名
df = ak.stock_individual_fund_flow_rank(indicator="今日")
print(df.head(10))

# 行业资金流向
df = ak.stock_sector_fund_flow_rank(indicator="今日", sector_type="行业资金流")
print(df.head())
```

#### 获取宏观经济数据
```python
# 获取CPI数据
df = ak.macro_china_cpi()
print(df.tail(12))

# 获取PMI数据
df = ak.macro_china_pmi()
print(df.tail(12))
```

---

## 💡 高频使用API推荐

### 📈 实时数据类 (推荐用于监控)

| API函数 | 功能描述 | 更新频率 | 用途 |
|---------|----------|----------|------|
| `stock_zh_a_spot_em()` | A股实时行情 | 实时 | 价格监控 |
| `stock_zh_a_tick_tx_js()` | 个股分时数据 | 实时 | 短线分析 |
| `stock_individual_fund_flow_rank()` | 资金流向排名 | 实时 | 资金监控 |
| `stock_hot_rank_em()` | 热门股票排行 | 实时 | 市场热点 |

### 📊 历史数据类 (推荐用于分析)

| API函数 | 功能描述 | 数据范围 | 用途 |
|---------|----------|----------|------|
| `stock_zh_a_hist()` | 个股历史行情 | 全历史 | 技术分析 |
| `index_zh_a_hist()` | 指数历史行情 | 全历史 | 基准分析 |
| `fund_etf_hist_em()` | ETF历史数据 | 全历史 | 基金分析 |
| `futures_main_sina()` | 期货主连数据 | 全历史 | 商品分析 |

### 🏢 基本面数据类 (推荐用于研究)

| API函数 | 功能描述 | 更新频率 | 用途 |
|---------|----------|----------|------|
| `stock_financial_abstract()` | 财务摘要 | 季报更新 | 基本面分析 |
| `stock_ipo_info()` | IPO信息 | 实时 | 新股分析 |
| `stock_dividen_detail()` | 分红送股 | 实时 | 价值投资 |
| `stock_repurchase_em()` | 股票回购 | 实时 | 公司行为 |

---

## 🔧 智能下载器集成

### 与AKShareEngine配合使用

本API文档与 [AKShareEngine](../../../../quant_system/DATA/intelligent_downloaders/engines/AKShareEngine.py) 完美配合：

```python
from quant_system.DATA.intelligent_downloaders.engines.AKShareEngine import AKShareEngine

# 实例化引擎
engine = AKShareEngine()

# 根据API文档配置数据获取
config = {
    "apis": [
        {
            "function": "stock_zh_a_spot_em",
            "params": {},
            "storage": "redis",  # 实时数据存储到HOT层
            "priority": "P0"     # 最高优先级
        },
        {
            "function": "stock_zh_a_hist", 
            "params": {"symbol": "000001", "period": "daily"},
            "storage": "clickhouse",  # 历史数据存储到WARM层
            "priority": "P1"
        }
    ]
}

# 执行数据下载
results = engine.batch_download(config)
```

### 性能优化建议

1. **并发控制**: AKShare无官方限频，但建议控制在300 QPS以内
2. **数据缓存**: 实时数据缓存到Redis，历史数据存储到ClickHouse
3. **错误处理**: 网络异常时自动重试，记录失败日志
4. **数据验证**: 关键数据与其他数据源交叉验证

---

## ⚠️ 使用注意事项

### 🚨 重要提醒

1. **数据来源**: AKShare数据来自公开网站，可能存在延迟
2. **免责声明**: 仅供学习研究，不构成投资建议
3. **网络依赖**: 需要稳定的网络连接
4. **版本兼容**: 建议定期更新AKShare版本

### 🛡️ 风险控制

1. **数据验证**: 关键决策数据应多源验证
2. **异常处理**: 做好网络超时和数据缺失的处理
3. **备用方案**: 准备备用数据源（如Tushare）
4. **监控告警**: 设置数据获取失败告警

---

## 📖 相关文档链接

### 🔗 系统集成
- [智能下载系统数据处理能力报告](../09_智能下载系统数据处理能力状态报告.md)
- [AKShareEngine源码](../../../../quant_system/DATA/intelligent_downloaders/engines/AKShareEngine.py)
- [四层存储架构](../../00_架构层/09_四层存储架构设计.md)

### 📚 官方资源
- [AKShare官方文档](https://akshare.akfamily.xyz/)
- [AKShare GitHub仓库](https://github.com/akfamily/akshare)
- [AKShare更新日志](https://akshare.akfamily.xyz/changelog.html)

### 🎯 使用案例
- [实时数据监控脚本](../../../../scripts/data/数据服务检查和启动器.py)
- [智能下载器配置](../../../../scripts/data/智能下载器统一启动器.py)
- [数据质量验证](../../../../quant_system/TESTS/data_tests/)

---

*本文档是AKShare数据源的专用使用指南，与DRY模块化规范完全兼容。建议配合Tushare和XtQuant形成完整的数据获取体系。*
