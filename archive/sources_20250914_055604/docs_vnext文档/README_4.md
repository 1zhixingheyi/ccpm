> 本文已合并至 vNext：../../docs_vnext/00_总览/附录/README_4.md

# Tushare API 数据汇总报告

本目录包含了从 Tushare 官网抓取并提取的所有 API 接口信息汇总。

## 📊 抓取统计
- **总计尝试**: 999 个页面 (doc_id: 1-999)
- **成功抓取**: 311 个页面
- **提取API**: 307 个接口
- **成功率**: 31.13%

## 📁 文件说明

### 🔥 主要文件

1. **`tushare_apis_summary.json`** - **推荐首先查看**
   - 包含所有 307 个 API 的精简信息
   - 字段：doc_id, api_name, interface_name, description, permission_level, points_cost, frequency_limit, parameter_count, output_field_count, has_examples
   - 便于快速浏览和筛选

2. **`tushare_apis_full.json`** - **详细数据**
   - 包含完整的 API 信息
   - 字段：完整参数列表、输出字段、示例代码、注意事项等
   - 用于深入了解具体接口详情

3. **`interface_index.json`** - **接口索引**
   - 按接口名称索引的快速查找表
   - 格式：接口名 → API信息摘要
   - 便于根据接口名快速定位

4. **`Tushare_API_Guide.ipynb`** - **快速入门Notebook** ⭐
   - 交互式的API使用指南
   - 包含环境配置、分类示例、数据分析工具
   - 适合快速上手和学习

5. **`Tushare_Complete_API_Docs.ipynb`** - **完整API文档** 📚
   - 包含258个接口的完整详细信息
   - 每个接口都有参数表格、输出字段、代码示例
   - 按功能分类，便于查找和使用

6. **`crawl_report.json`** - **爬取报告**
   - 记录了爬取过程的详细统计
   - 成功页面列表、失败页面列表
   - 用于了解数据完整性

## 🎯 使用建议

### 快速上手 🚀
1. **新手入门**: 打开 `Tushare_API_Guide.ipynb` 直接运行学习
2. **查找接口**: 使用 `tushare_apis_summary.json` 快速浏览
3. **详细使用**: 打开 `Tushare_Complete_API_Docs.ipynb` 查看完整文档

### 按需查找 🔍
- **交互式学习**: 使用 `Tushare_API_Guide.ipynb` (推荐新手)
- **完整参考**: 使用 `Tushare_Complete_API_Docs.ipynb` (全面详细)
- **快速查找**: 使用 `interface_index.json` 按接口名定位
- **数据概览**: 查看 `tushare_apis_summary.json` 了解所有接口
- **爬取情况**: 查看 `crawl_report.json` 了解数据完整性

## 📋 数据字段说明

### API摘要字段 (summary)
- `doc_id`: 文档ID
- `api_name`: API名称/标题
- `interface_name`: 接口函数名 (如: stock_basic, daily等)
- `description`: API描述
- `permission_level`: 权限等级要求
- `points_cost`: 积分消耗
- `frequency_limit`: 频次限制
- `parameter_count`: 参数数量
- `output_field_count`: 输出字段数量
- `has_examples`: 是否包含示例代码

### API完整数据字段 (full)
- 基础信息: doc_id, api_name, description, interface_name
- 权限信息: permission_level, points_cost, frequency_limit
- 参数详情: parameters[] (name, type, required, description)
- 输出字段: output_fields[] (name, type, description)
- 示例代码: examples[] (title, code, language)
- 注意事项: notes[]

## 🔍 常见用途

1. **接口选择**: 根据功能需求选择合适的API
2. **成本评估**: 根据积分消耗和频次限制规划调用策略
3. **参数构建**: 查看参数要求构建正确的API调用
4. **数据理解**: 了解返回字段含义和数据结构
5. **代码开发**: 参考示例代码进行开发

## 📝 更新时间
生成时间: 2025-08-24 21:24

---
*此数据集基于 Tushare Pro 官方文档抓取生成，仅供学习和研究使用。*
