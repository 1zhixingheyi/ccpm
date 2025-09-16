> 本文已合并至 vNext：../../docs_vnext/10_数据生命周期/10.1_数据接口配置/附录/akshare_apis_summary.md

# AKShare API 完整汇总

- **总API数量**: 970
- **AKShare版本**: 2024.08
- **提取状态**: success

## 按分类汇总

### 债券数据 (37 个API)

#### ak.bond_info_cm

- **描述**: 中国外汇交易中心暨全国银行间同业拆借中心-数据-债券信息-信息查询
- **数据源**: https://www.chinamoney.com.cn/chinese/scsjzqxx/

**输入参数**:
- `bond_name` (str)*: bond_name=""; 默认为空
- `bond_code` (str)*: bond_code=""; 默认为空
- `bond_issue` (str)*: bond_issue=""; 默认为空, 通过 ak.bond_info_cm_query() 查询相关参数
- `bond_type` (str)*: bond_type=""; 默认为空, 通过 ak.bond_info_cm_query() 查询相关参数
- `coupon_type` (str)*: coupon_type=""; 默认为空, 通过 ak.bond_info_cm_query() 查询相关参数
- `issue_year` (str)*: issue_year=""; 默认为空
- `underwriter` (str)*: underwriter=""; 默认为空, 通过 ak.bond_info_cm_query() 查询相关参数
- `grade` (str)*: grade=""; 默认为空

**输出字段**:
- `债券简称` (object): -
- `债券代码` (object): -
- `发行人/受托机构` (object): -
- `债券类型` (object): -
- `发行日期` (object): -
- `最新债项评级` (object): -
- `查询代码` (object): -

**示例代码**:
```python
import akshare as ak

bond_info_cm_df = ak.bond_info_cm(bond_name="", bond_code="", bond_issue="", bond_type="短期融资券", coupon_type="零息式", issue_year="2019", grade="A-1", underwriter="重庆农村商业银行股份有限公司")
print(bond_info_cm_df)
```

**标签**: 外汇, cm, bond, info, 债券, 债券数据

---

#### ak.bond_info_detail_cm

- **描述**: 中国外汇交易中心暨全国银行间同业拆借中心-数据-债券信息-信息查询-债券详情
- **数据源**: https://www.chinamoney.com.cn/chinese/zqjc/?bondDefinedCode=egfjh08154

**输入参数**:
- `symbol` (str)*: symbol="19万林投资CP001"; 通过 ak.bond_info_cm() 查询 债券简称

**输出字段**:
- `name` (object): -
- `value` (object): -

**示例代码**:
```python
import akshare as ak

bond_info_detail_cm_df = ak.bond_info_detail_cm(symbol="19万林投资CP001")
print(bond_info_detail_cm_df)
```

**标签**: 外汇, cm, bond, info, 债券, 债券数据, detail

---

#### ak.bond_cash_summary_sse

- **描述**: 上登债券信息网-市场数据-市场统计-市场概览-债券现券市场概览
- **数据源**: https://bond.sse.com.cn/data/statistics/overview/bondow/
- **使用限制**: 单次返回指定交易日的债券现券市场概览数据

**输入参数**:
- `date` (str)*: date='20200111'

**输出字段**:
- `债券现货` (object): -
- `托管只数` (int64): -
- `托管市值` (float64): 注意单位: 亿元
- `托管面值` (float64): 注意单位: 亿元
- `数据日期` (object): -

**示例代码**:
```python
import akshare as ak

bond_cash_summary_sse_df = ak.bond_cash_summary_sse(date='20210111')
print(bond_cash_summary_sse_df)
```

**标签**: summary, sse, bond, cash, 债券, 债券数据

---

#### ak.bond_deal_summary_sse

- **描述**: 上登债券信息网-市场数据-市场统计-市场概览-债券成交概览
- **数据源**: http://bond.sse.com.cn/data/statistics/overview/turnover/
- **使用限制**: 单次返回指定交易日的债券成交概览数据

**输入参数**:
- `date` (str)*: date='20200104'

**输出字段**:
- `债券类型` (object): -
- `当日成交笔数` (int64): -
- `当日成交金额` (float64): 注意单位: 万元
- `当年成交笔数` (int64): -
- `当年成交金额` (float64): 注意单位: 万元
- `数据日期` (object): -

**示例代码**:
```python
import akshare as ak

bond_summary_sse_df = ak.bond_deal_summary_sse(date='20210104')
print(bond_summary_sse_df)
```

**标签**: summary, sse, bond, deal, 债券, 债券数据

---

#### ak.bond_debt_nafmii

- **描述**: 中国银行间市场交易商协会-非金融企业债务融资工具注册信息系统
- **数据源**: http://zhuce.nafmii.org.cn/fans/publicQuery/manager
- **使用限制**: 单次获取指定 page 页面数据的 50 条数据

**输入参数**:
- `page` (str)*: page="1", 需要获取第 page 页

**输出字段**:
- `债券名称` (object): -
- `品种` (object): -
- `注册或备案` (object): -
- `金额` (float64): 注意单位：亿元
- `注册通知书文号` (object): -
- `更新日期` (object): -
- `项目状态` (object): -

**示例代码**:
```python
import akshare as ak

bond_debt_nafmii_df = ak.bond_debt_nafmii(page="2")
print(bond_debt_nafmii_df)
```

**标签**: nafmii, debt, 债券数据, bond

---

#### ak.bond_spot_quote

- **描述**: 中国外汇交易中心暨全国银行间同业拆借中心-市场数据-市场行情-债券市场行情-现券市场做市报价
- **数据源**: https://www.chinamoney.com.cn/chinese/mkdatabond/
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `报价机构` (object): 
- `债券简称` (object): 
- `买入净价` (float64): 注意单位: 元
- `卖出净价` (float64): 注意单位: 元
- `买入收益率` (float64): 注意单位: %
- `卖出收益率` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

bond_spot_quote_df = ak.bond_spot_quote()
print(bond_spot_quote_df)
```

**标签**: 债券, 外汇, 行情, quote, bond, spot, 债券数据

---

#### ak.bond_spot_deal

- **描述**: 中国外汇交易中心暨全国银行间同业拆借中心-市场数据-市场行情-债券市场行情-现券市场成交行情
- **数据源**: https://www.chinamoney.com.cn/chinese/mkdatabond/
- **使用限制**: 单次返回所有即期数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `债券简称` (object): -
- `成交净价` (float64): 注意单位: 元
- `最新收益率` (float64): 注意单位: %
- `涨跌` (float64): 注意单位: BP
- `加权收益率` (float64): 注意单位: %
- `交易量` (float64): 注意单位: 亿

**示例代码**:
```python
import akshare as ak

bond_spot_deal_df = ak.bond_spot_deal()
print(bond_spot_deal_df)
```

**标签**: 债券, 外汇, 行情, bond, deal, spot, 债券数据

---

#### ak.bond_china_yield

- **描述**: 中国债券信息网-国债及其他债券收益率曲线
- **数据源**: https://yield.chinabond.com.cn/cbweb-pbc-web/pbc/historyQuery?startDate=2019-02-07&endDate=2020-02-04&gjqx=0&qxId=ycqx&locale=cn_ZH
- **使用限制**: 单次返回所有指定日期间 start_date 到 end_date 需要小于一年的所有数据

**输入参数**:
- `start_date` (str)*: start_date="20190204", 指定开始日期; start_date 到 end_date 需要小于一年
- `end_date` (str)*: end_date="20200204", 指定结束日期; start_date 到 end_date 需要小于一年

**输出字段**:
- `曲线名称` (object): 
- `日期` (object): 
- `3月` (float64): 
- `6月` (float64): 
- `1年` (float64): 
- `3年` (float64): 
- `5年` (float64): 
- `7年` (float64): 
- `10年` (float64): 
- `30年` (float64): 

**示例代码**:
```python
import akshare as ak

bond_china_yield_df = ak.bond_china_yield(start_date="20210201", end_date="20220201")
print(bond_china_yield_df)
```

**标签**: yield, bond, china, 债券, 债券数据

---

#### ak.bond_zh_hs_spot

- **描述**: 新浪财经-债券-沪深债券-实时行情数据
- **数据源**: https://vip.stock.finance.sina.com.cn/mkt/#hs_z
- **使用限制**: 单次返回所有沪深债券的实时行情数据

**输入参数**:
- `start_page` (str)*: start_page="1"; 开始获取的页面，每页 80 条数据
- `end_page` (str)*: end_page="10"; 结束获取的页面，每页 80 条数据

**输出字段**:
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌额` (float64): -
- `涨跌幅` (float64): -
- `买入` (float64): -
- `卖出` (float64): -
- `昨收` (float64): -
- `今开` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `成交量` (int64): 注意单位: 手
- `成交额` (int64): 注意单位: 万

**示例代码**:
```python
import akshare as ak

bond_zh_hs_spot_df = ak.bond_zh_hs_spot(start_page="1", end_page="5")
print(bond_zh_hs_spot_df)
```

**标签**: zh, 债券, 行情, hs, bond, spot, 债券数据, 实时

---

#### ak.bond_zh_hs_daily

- **描述**: 新浪财经-债券-沪深债券-历史行情数据, 历史数据按日频率更新
- **数据源**: https://money.finance.sina.com.cn/bond/quotes/sh019315.html
- **使用限制**: 单次返回具体某个沪深转债的所有历史行情数据

**输入参数**:
- `symbol` (str)*: symbol="sh010107"

**输出字段**:
- `date` (object): -
- `open` (float64): -
- `high` (float64): -
- `low` (float64): -
- `close` (float64): -
- `volume` (float64): -

**示例代码**:
```python
import akshare as ak

bond_zh_hs_daily_df = ak.bond_zh_hs_daily(symbol="sh010107")
print(bond_zh_hs_daily_df)
```

**标签**: zh, 行情, hs, bond, 历史, daily, 债券, 债券数据

---

#### ak.bond_cb_profile_sina

- **描述**: 新浪财经-债券-可转债-详情资料
- **数据源**: https://money.finance.sina.com.cn/bond/info/sz128039.html
- **使用限制**: 单次返回指定 symbol 的可转债-详情资料数据

**输入参数**:
- `symbol` (str)*: symbol="sz128039"; 带市场标识的转债代码

**输出字段**:
- `item` (object): -
- `value` (object): -

**示例代码**:
```python
import akshare as ak

bond_cb_profile_sina_df = ak.bond_cb_profile_sina(symbol="sz128039")
print(bond_cb_profile_sina_df)
```

**标签**: sina, bond, 债券, profile, cb, 债券数据

---

#### ak.bond_cb_summary_sina

- **描述**: 新浪财经-债券-可转债-债券概况
- **数据源**: https://money.finance.sina.com.cn/bond/quotes/sh155255.html
- **使用限制**: 单次返回指定 symbol 的可转债-债券概况数据

**输入参数**:
- `symbol` (str)*: symbol="sh155255"; 带市场标识的转债代码

**输出字段**:
- `item` (object): -
- `value` (object): -

**示例代码**:
```python
import akshare as ak

bond_cb_summary_sina_df = ak.bond_cb_summary_sina(symbol="sh155255")
print(bond_cb_summary_sina_df)
```

**标签**: summary, bond, 债券, sina, cb, 债券数据

---

#### ak.bond_zh_hs_cov_spot

- **描述**: 新浪财经-沪深可转债数据
- **数据源**: https://vip.stock.finance.sina.com.cn/mkt/#hskzz_z
- **使用限制**: 单次返回所有沪深可转债的实时行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `-` (-): 不逐一列出

**示例代码**:
```python
import akshare as ak

bond_zh_hs_cov_spot_df = ak.bond_zh_hs_cov_spot()
print(bond_zh_hs_cov_spot_df)
```

**标签**: zh, cov, hs, bond, spot, 债券数据

---

#### ak.bond_zh_hs_cov_daily

- **描述**: 新浪财经-历史行情数据，日频率更新, 新上的标的需要次日更新数据
- **数据源**: https://biz.finance.sina.com.cn/suggest/lookup_n.php?q=sh110048
- **使用限制**: 单次返回具体某个沪深可转债的所有历史行情数据

**输入参数**:
- `symbol` (str)*: symbol="sh113542"

**输出字段**:
- `date` (object): -
- `open` (float64): -
- `high` (float64): -
- `low` (float64): -
- `close` (float64): -
- `volume` (float64): -

**示例代码**:
```python
import akshare as ak

bond_zh_hs_cov_daily_df = ak.bond_zh_hs_cov_daily(symbol="sz128039")
print(bond_zh_hs_cov_daily_df)
```

**标签**: zh, cov, 行情, hs, bond, 历史, daily, 债券数据

---

#### ak.bond_zh_hs_cov_min

- **描述**: 东方财富网-可转债-分时行情
- **数据源**: https://quote.eastmoney.com/concept/sz128039.html
- **使用限制**: 单次返回指定可转债、指定频率、复权调整和时间区间的分时数据, 其中 1 分钟数据只返回近 1 个交易日数据且不复权; 其余 period 只能获取近期的数据

**输入参数**:
- `symbol` (str)*: symbol='sz123106'; 转债代码
- `period` (str)*: period='5'; choice of {'1', '5', '15', '30', '60'}; 其中 1 分钟数据返回近 1 个交易日数据且不复权
- `adjust` (str)*: adjust=''; choice of {'', 'qfq', 'hfq'}; '': 不复权, 'qfq': 前复权, 'hfq': 后复权, 其中 1 分钟数据返回近 1 个交易日数据且不复权
- `start_date` (str)*: start_date="1979-09-01 09:32:00"; 日期时间; 默认返回所有数据
- `end_date` (str)*: end_date="2222-01-01 09:32:00"; 日期时间; 默认返回所有数据

**输出字段**:
- `时间` (object): -
- `开盘` (float64): -
- `收盘` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `成交量` (float64): 注意单位: 手
- `成交额` (float64): -
- `最新价` (float64): -

**示例代码**:
```python
import akshare as ak

bond_zh_hs_cov_min_df = ak.bond_zh_hs_cov_min(symbol="sz123124", period='1', adjust='', start_date="1979-09-01 09:32:00", end_date="2222-01-01 09:32:00")
print(bond_zh_hs_cov_min_df)
```

**标签**: zh, cov, 行情, hs, bond, min, 债券数据

---

#### ak.bond_zh_hs_cov_pre_min

- **描述**: 东方财富网-可转债-分时行情-盘前分时
- **数据源**: https://quote.eastmoney.com/concept/sz128039.html
- **使用限制**: 单次返回指定可转债在最近一个交易日的盘前分时数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `开盘` (float64): -
- `收盘` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `成交量` (float64): 注意单位: 手
- `成交额` (float64): -
- `最新价` (float64): -

**示例代码**:
```python
import akshare as ak

bond_zh_hs_cov_pre_min_df = ak.bond_zh_hs_cov_pre_min(symbol="sh113570")
print(bond_zh_hs_cov_pre_min_df)
```

**标签**: zh, cov, 行情, pre, hs, bond, min, 债券数据

---

#### ak.bond_zh_cov

- **描述**: 东方财富网-数据中心-新股数据-可转债数据一览表
- **数据源**: https://data.eastmoney.com/kzz/default.html
- **使用限制**: 单次返回当前交易时刻的所有可转债数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `债券代码` (object): -
- `债券简称` (object): -
- `申购日期` (object): -
- `申购代码` (object): -
- `申购上限` (float64): 注意单位: 万元
- `正股代码` (object): -
- `正股简称` (object): -
- `正股价` (float64): -
- `转股价` (float64): -
- `转股价值` (float64): -
- `债现价` (float64): -
- `转股溢价率` (float64): 注意单位: %
- `原股东配售-股权登记日` (float64): -
- `原股东配售-每股配售额` (object): -
- `发行规模` (float64): 注意单位: 亿元
- `中签号发布日` (object): -
- `中签率` (float64): 注意单位: %
- `上市时间` (object): -
- `信用评级` (object): -

**示例代码**:
```python
import akshare as ak

bond_zh_cov_df = ak.bond_zh_cov()
print(bond_zh_cov_df)
```

**标签**: zh, cov, 债券数据, bond

---

#### ak.bond_zh_cov_info

- **描述**: 东方财富网-数据中心-新股数据-可转债详情
- **数据源**: https://data.eastmoney.com/kzz/detail/123121.html
- **使用限制**: 单次返回指定 symbol 的可转债详情数据

**输入参数**:
- `symbol` (str)*: symbol="123121"; 可转债代码
- `indicator` (str)*: indicator="基本信息"; choice of {"基本信息", "中签号", "筹资用途", "重要日期"}, 其中 "可转债重要条款" 在 "基本信息中"

**输出字段**:
- `债券代码` (object): 返回 67 个字段

**示例代码**:
```python
import akshare as ak

bond_zh_cov_info_df = ak.bond_zh_cov_info(symbol="123121", indicator="基本信息")
print(bond_zh_cov_info_df)
```

**标签**: zh, cov, bond, info, 债券数据

---

#### ak.bond_zh_cov_info_ths

- **描述**: 同花顺-数据中心-可转债
- **数据源**: https://data.10jqka.com.cn/ipo/bond/
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `债券代码` (object): -
- `债券简称` (object): -
- `申购日期` (object): -
- `申购代码` (object): -
- `原股东配售码` (object): -
- `每股获配额` (float64): -
- `计划发行量` (float64): -
- `实际发行量` (float64): -
- `中签公布日` (object): -
- `中签号` (object): -
- `上市日期` (object): -
- `正股代码` (object): -
- `正股简称` (object): -
- `转股价格` (float64): -
- `到期时间` (object): -
- `中签率` (object): 注意单位: %

**示例代码**:
```python
import akshare as ak

bond_zh_cov_info_ths_df = ak.bond_zh_cov_info_ths()
print(bond_zh_cov_info_ths_df)
```

**标签**: ths, zh, cov, bond, info, 债券数据

---

#### ak.bond_cov_comparison

- **描述**: 东方财富网-行情中心-债券市场-可转债比价表
- **数据源**: https://quote.eastmoney.com/center/fullscreenlist.html#convertible_comparison
- **使用限制**: 单次返回当前交易时刻的所有可转债比价数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int32): -
- `转债代码` (object): -
- `转债名称` (object): -
- `转债最新价` (object): -
- `转债涨跌幅` (object): 注意单位: %
- `正股代码` (object): -
- `正股名称` (object): -
- `正股最新价` (object): -
- `正股涨跌幅` (object): 注意单位: %
- `转股价` (object): -
- `转股价值` (object): -
- `转股溢价率` (object): 注意单位: %
- `纯债溢价率` (object): 注意单位: %
- `回售触发价` (object): -
- `强赎触发价` (object): -
- `到期赎回价` (object): -
- `纯债价值` (float64): -
- `开始转股日` (object): -
- `上市日期` (object): -
- `申购日期` (object): -

**示例代码**:
```python
import akshare as ak

bond_cov_comparison_df = ak.bond_cov_comparison()
print(bond_cov_comparison_df)
```

**标签**: cov, 行情, bond, comparison, 债券, 债券数据

---

#### ak.bond_zh_cov_value_analysis

- **描述**: 东方财富网-行情中心-新股数据-可转债数据-可转债溢价率分析
- **数据源**: https://data.eastmoney.com/kzz/detail/113527.html
- **使用限制**: 单次返回所有可转债溢价率分析数据；此接口同 bond_zh_cov_value_analysis

**输入参数**:
- `symbol` (str)*: symbol="113527"; 可转债代码

**输出字段**:
- `日期` (object): -
- `收盘价` (float64): 注意单位: 元
- `纯债价值` (float64): 注意单位: 元
- `转股价值` (float64): 注意单位: 元
- `纯债溢价率` (float64): 注意单位: %
- `转股溢价率` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

bond_zh_cov_value_analysis_df = ak.bond_zh_cov_value_analysis(symbol="113527")
print(bond_zh_cov_value_analysis_df)
```

**标签**: zh, cov, 行情, bond, analysis, value, 债券数据

---

#### ak.bond_sh_buy_back_em

- **描述**: 东方财富网-行情中心-债券市场-上证质押式回购
- **数据源**: https://quote.eastmoney.com/center/gridlist.html#bond_sh_buyback
- **使用限制**: 单次返回所有行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌额` (float64): -
- `涨跌幅` (float64): -
- `今开` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `昨收` (float64): -
- `成交量` (float64): -
- `成交额` (float64): -

**示例代码**:
```python
import akshare as ak

bond_sh_buy_back_em_df = ak.bond_sh_buy_back_em()
print(bond_sh_buy_back_em_df)
```

**标签**: em, back, buy, 债券, 行情, bond, sh, 债券数据

---

#### ak.bond_sz_buy_back_em

- **描述**: 东方财富网-行情中心-债券市场-深证质押式回购
- **数据源**: https://quote.eastmoney.com/center/gridlist.html#bond_sz_buyback
- **使用限制**: 单次返回所有行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌额` (float64): -
- `涨跌幅` (float64): -
- `今开` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `昨收` (float64): -
- `成交量` (float64): -
- `成交额` (float64): -

**示例代码**:
```python
import akshare as ak

bond_sz_buy_back_em_df = ak.bond_sz_buy_back_em()
print(bond_sz_buy_back_em_df)
```

**标签**: em, back, buy, 行情, bond, sz, 债券, 债券数据

---

#### ak.bond_buy_back_hist_em

- **描述**: 东方财富网-行情中心-债券市场-质押式回购-历史数据
- **数据源**: https://quote.eastmoney.com/center/gridlist.html#bond_sh_buyback
- **使用限制**: 单次返回所有历史行情数据

**输入参数**:
- `symbol` (str)*: symbol="204001"; 质押式回购代码

**输出字段**:
- `日期` (int64): -
- `开盘` (float64): -
- `收盘` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `成交量` (float64): -
- `成交额` (float64): -

**示例代码**:
```python
import akshare as ak

bond_buy_back_hist_em_df = ak.bond_buy_back_hist_em(symbol="204001")
print(bond_buy_back_hist_em_df)
```

**标签**: em, back, buy, 债券, 行情, bond, 历史, hist, 债券数据

---

#### ak.bond_cb_jsl

- **描述**: 集思录可转债实时数据，包含行情数据（涨跌幅，成交量和换手率等）及可转债基本信息（转股价，溢价率和到期收益率等）
- **数据源**: https://www.jisilu.cn/data/cbnew/#cb
- **使用限制**: 单次返回当前交易时刻的所有数据

**输入参数**:
- `cookie` (str)*: cookie=''; 此处输入您的集思录 cookie 就可以获取完整数据，否则只能返回前 30 条

**输出字段**:
- `代码` (object): -
- `转债名称` (object): -
- `现价` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `正股代码` (object): -
- `正股名称` (object): -
- `正股价` (float64): -
- `正股涨跌` (float64): 注意单位: %
- `正股PB` (float64): -
- `转股价` (float64): -
- `转股价值` (float64): -
- `转股溢价率` (float64): 注意单位: %
- `债券评级` (object): -
- `回售触发价` (float64): -
- `强赎触发价` (float64): -
- `转债占比` (float64): 注意单位: %
- `到期时间` (object): -
- `剩余年限` (float64): -
- `剩余规模` (float64): 注意单位: 亿元
- `成交额` (float64): 注意单位: 万元
- `换手率` (float64): 注意单位: %
- `到期税前收益` (float64): 注意单位: %
- `双低` (float64): -

**示例代码**:
```python
import akshare as ak

bond_cb_jsl_df = ak.bond_cb_jsl(cookie="您的集思录 cookie")
print(bond_cb_jsl_df)
```

**标签**: jsl, 行情, bond, cb, 债券数据, 实时

---

#### ak.bond_cb_redeem_jsl

- **描述**: 集思录可转债-强赎
- **数据源**: https://www.jisilu.cn/data/cbnew/#redeem
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `代码` (object): -
- `名称` (object): -
- `现价` (float64): -
- `正股代码` (object): -
- `正股名称` (object): -
- `规模` (float64): 注意单位: 亿
- `剩余规模` (float64): -
- `转股起始日` (object): -
- `最后交易日` (object): -
- `到期日` (object): -
- `转股价` (float64): -
- `强赎触发比` (int64): 注意单位: %
- `强赎触发价` (float64): -
- `正股价` (float64): -
- `强赎价` (float64): -
- `强赎天计数` (object): -
- `强赎条款` (object): -
- `强赎状态` (object): -

**示例代码**:
```python
import akshare as ak

bond_cb_redeem_jsl_df = ak.bond_cb_redeem_jsl()
print(bond_cb_redeem_jsl_df)
```

**标签**: jsl, bond, redeem, cb, 债券数据

---

#### ak.bond_cb_index_jsl

- **描述**: 可转债-集思录可转债等权指数
- **数据源**: https://www.jisilu.cn/web/data/cb/index
- **使用限制**: 单次返回所有历史数据数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `price_dt` (object): 日期
- `price` (float64): 指数
- `amount` (float64): 剩余规模(亿元)
- `volume` (float64): 成交额(亿元)
- `count` (int64): 数量
- `increase_val` (float64): 涨跌
- `increase_rt` (float64): 涨幅
- `avg_price` (float64): 平均价格(元)
- `mid_price` (float64): 中位数价格(元)
- `mid_convert_value` (float64): 中位数转股价值
- `avg_dblow` (float64): 平均双底
- `avg_premium_rt` (float64): 平均溢价率
- `mid_premium_rt` (float64): 中位数溢价率
- `avg_ytm_rt` (float64): 平均收益率
- `turnover_rt` (float64): 换手率
- `price_90` (int64): >90
- `price_90_100` (int64): 90~100
- `price_100_110` (int64): 100~110
- `price_110_120` (int64): 110~120
- `price_120_130` (int64): 120~130
- `price_130` (int64): >130
- `increase_rt_90` (float64): >90涨幅
- `increase_rt_90_100` (float64): 90~100涨幅
- `increase_rt_100_110` (float64): 100~110涨幅
- `increase_rt_110_120` (float64): 110~120涨幅
- `increase_rt_120_130` (float64): 120~130涨幅
- `increase_rt_130` (float64): >130涨幅
- `idx_price` (float64): 沪深300指数
- `idx_increase_rt` (float64): 沪深300指数涨幅

**示例代码**:
```python
import akshare as ak

bond_cb_index_jsl_df = ak.bond_cb_index_jsl()
print(bond_cb_index_jsl_df)
```

**标签**: jsl, index, 指数, bond, cb, 债券数据

---

#### ak.bond_cb_adj_logs_jsl

- **描述**: 集思录-单个可转债的转股价格-调整记录
- **数据源**: https://app.jisilu.cn/data/cbnew/#cb; 点击带红色星号的转股价会弹出转股价调整记录
- **使用限制**: 返回当前时刻该可转债的所有转股价格调整记录

**输入参数**:
- `symbol` (str)*: symbol="128013"; 可转债代码

**输出字段**:
- `转债名称` (object): -
- `股东大会日` (object): -
- `下修前转股价` (float64): -
- `下修后转股价` (float64): -
- `新转股价生效日期` (object): -
- `下修底价` (float64): -

**示例代码**:
```python
import akshare as ak

bond_convert_adj_logs_jsl_df = ak.bond_cb_adj_logs_jsl(symbol="128013")
print(bond_convert_adj_logs_jsl_df)
```

**标签**: jsl, logs, adj, bond, cb, 债券数据

---

#### ak.bond_china_close_return

- **描述**: 收盘收益率曲线历史数据, 该接口只能获取近 3 个月的数据，且每次获取的数据不超过 1 个月
- **数据源**: https://www.chinamoney.com.cn/chinese/bkcurvclosedyhis/?bondType=CYCC000&reference=1

**输入参数**:
- `symbol` (str)*: symbol="政策性金融债(进出口行)"; 通过网页查询或调用 **ak.bond_china_close_return_map()** 获取
- `period` (str)*: period: str = "1"; 期限间隔, choice of {'0.1', '0.5', '1'}
- `start_date` (str)*: start_date="20231101"; 结束日期, 结束日期和开始日期不要超过 1 个月
- `end_date` (str)*: end_date="20231101"; 结束日期, 结束日期和开始日期不要超过 1 个月

**输出字段**:
- `日期` (object): -
- `期限` (float64): -
- `到期收益率` (float64): -
- `即期收益率` (float64): -
- `远期收益率` (float64): -

**示例代码**:
```python
import akshare as ak

bond_china_close_return_df = ak.bond_china_close_return(symbol="国债", period="1", start_date="20231101", end_date="20231101")
print(bond_china_close_return_df)
```

**标签**: close, return, bond, china, 历史, 债券数据

---

#### ak.bond_zh_us_rate

- **描述**: 东方财富网-数据中心-经济数据-中美国债收益率历史数据
- **数据源**: https://data.eastmoney.com/cjsj/zmgzsyl.html
- **使用限制**: 返回 start_date 开始后的所有交易日的数据; 数据从 19901219 开始

**输入参数**:
- `start_date` (str)*: start_date="19901219"

**输出字段**:
- `日期` (object): -
- `中国国债收益率2年` (float64): -
- `中国国债收益率5年` (float64): -
- `中国国债收益率10年` (float64): -
- `中国国债收益率30年` (float64): -
- `中国国债收益率10年-2年` (float64): -
- `中国GDP年增率` (float64): -
- `美国国债收益率2年` (float64): -
- `美国国债收益率5年` (float64): -
- `美国国债收益率10年` (float64): -
- `美国国债收益率30年` (float64): -
- `美国国债收益率10年-2年` (float64): -
- `美国GDP年增率` (float64): -

**示例代码**:
```python
import akshare as ak

bond_zh_us_rate_df = ak.bond_zh_us_rate(start_date="19901219")
print(bond_zh_us_rate_df)
```

**标签**: zh, bond, us, 历史, 债券数据, rate

---

#### ak.bond_treasure_issue_cninfo

- **描述**: 巨潮资讯-数据中心-专题统计-债券报表-债券发行-国债发行
- **数据源**: https://webapi.cninfo.com.cn/#/thematicStatistics

**输入参数**:
- `start_date` (str)*: start_date="20210911"
- `end_date` (str)*: end_date="20211110"

**输出字段**:
- `债券代码` (object): -
- `债券简称` (object): -
- `发行起始日` (object): -
- `发行终止日` (object): -
- `计划发行总量` (float64): 注意单位: 亿元
- `实际发行总量` (float64): 注意单位: 亿元
- `发行价格` (float64): 注意单位: 元
- `单位面值` (int64): 注意单位: 元
- `缴款日` (object): -
- `增发次数` (int64): -
- `交易市场` (object): -
- `发行方式` (object): -
- `发行对象` (object): -
- `公告日期` (object): -
- `债券名称` (object): -

**示例代码**:
```python
import akshare as ak

bond_treasure_issue_cninfo_df = ak.bond_treasure_issue_cninfo(start_date="20210910", end_date="20211109")
print(bond_treasure_issue_cninfo_df)
```

**标签**: issue, treasure, bond, cninfo, 债券, 债券数据

---

#### ak.bond_local_government_issue_cninfo

- **描述**: 巨潮资讯-数据中心-专题统计-债券报表-债券发行-地方债发行
- **数据源**: https://webapi.cninfo.com.cn/#/thematicStatistics

**输入参数**:
- `start_date` (str)*: start_date="20210911"
- `end_date` (str)*: end_date="20211110"

**输出字段**:
- `债券代码` (object): -
- `债券简称` (object): -
- `发行起始日` (object): -
- `发行终止日` (object): -
- `计划发行总量` (float64): 注意单位: 亿元
- `实际发行总量` (float64): 注意单位: 亿元
- `发行价格` (float64): 注意单位: 元
- `单位面值` (int64): 注意单位: 元
- `缴款日` (object): -
- `增发次数` (int64): -
- `交易市场` (object): -
- `发行方式` (object): -
- `发行对象` (object): -
- `公告日期` (object): -
- `债券名称` (object): -

**示例代码**:
```python
import akshare as ak

bond_local_government_issue_cninfo_df = ak.bond_local_government_issue_cninfo(start_date="20210911", end_date="20211110")
print(bond_local_government_issue_cninfo_df)
```

**标签**: issue, local, bond, government, cninfo, 债券, 债券数据

---

#### ak.bond_corporate_issue_cninfo

- **描述**: 巨潮资讯-数据中心-专题统计-债券报表-债券发行-企业债发行
- **数据源**: https://webapi.cninfo.com.cn/#/thematicStatistics

**输入参数**:
- `start_date` (str)*: start_date="20210911"
- `end_date` (str)*: end_date="20211110"

**输出字段**:
- `债券代码` (object): -
- `债券简称` (object): -
- `公告日期` (object): -
- `交易所网上发行起始日` (object): -
- `交易所网上发行终止日` (object): -
- `计划发行总量` (float64): 注意单位: 万元
- `实际发行总量` (float64): 注意单位: 万元
- `发行面值` (float64): -
- `发行价格` (int64): 注意单位: 元
- `发行方式` (object): -
- `发行对象` (object): -
- `发行范围` (object): -
- `承销方式` (object): -
- `最小认购单位` (float64): 注意单位: 万元
- `募资用途说明` (object): -
- `最低认购额` (float64): 注意单位: 万元
- `债券名称` (object): -

**示例代码**:
```python
import akshare as ak

bond_corporate_issue_cninfo_df = ak.bond_corporate_issue_cninfo(start_date="20210911", end_date="20211110")
print(bond_corporate_issue_cninfo_df)
```

**标签**: issue, corporate, bond, cninfo, 债券, 债券数据

---

#### ak.bond_cov_issue_cninfo

- **描述**: 巨潮资讯-数据中心-专题统计-债券报表-债券发行-可转债发行
- **数据源**: https://webapi.cninfo.com.cn/#/thematicStatistics

**输入参数**:
- `start_date` (str)*: start_date="20210913"
- `end_date` (str)*: end_date="20211112"

**输出字段**:
- `债券代码` (object): -
- `债券简称` (object): -
- `公告日期` (object): -
- `发行起始日` (object): -
- `发行终止日` (object): -
- `计划发行总量` (float64): 注意单位: 万元
- `实际发行总量` (float64): 注意单位: 万元
- `发行面值` (int64): 注意单位: 元
- `发行价格` (float64): 注意单位: 元
- `发行方式` (object): -
- `发行对象` (object): -
- `发行范围` (object): -
- `承销方式` (object): -
- `募资用途说明` (object): -
- `初始转股价格` (float64): 注意单位: 元
- `转股开始日期` (object): -
- `转股终止日期` (object): -
- `网上申购日期` (object): -
- `网上申购代码` (object): -
- `网上申购简称` (object): -
- `网上申购数量上限` (float64): 注意单位: 万元
- `网上申购数量下限` (float64): 注意单位: 万元
- `网上申购单位` (float64): -
- `网上申购中签结果公告日及退款日` (object): -
- `优先申购日` (object): -
- `配售价格` (float64): 注意单位: 元
- `债权登记日` (object): -
- `优先申购缴款日` (object): -
- `转股代码` (object): -
- `交易市场` (object): -
- `债券名称` (object): -

**示例代码**:
```python
import akshare as ak

bond_cov_issue_cninfo_df = ak.bond_cov_issue_cninfo(start_date="20210913", end_date="20211112")
print(bond_cov_issue_cninfo_df)
```

**标签**: issue, cov, bond, cninfo, 债券, 债券数据

---

#### ak.bond_cov_stock_issue_cninfo

- **描述**: 巨潮资讯-数据中心-专题统计-债券报表-债券发行-可转债转股
- **数据源**: https://webapi.cninfo.com.cn/#/thematicStatistics

**输入参数**:
- `-` (-): -

**输出字段**:
- `债券代码` (object): -
- `债券简称` (object): -
- `公告日期` (object): -
- `转股代码` (object): -
- `转股简称` (object): -
- `转股价格` (float64): 注意单位: 元
- `自愿转换期起始日` (object): -
- `自愿转换期终止日` (object): -
- `标的股票` (object): -
- `债券名称` (object): -

**示例代码**:
```python
import akshare as ak

bond_cov_stock_issue_cninfo_df = ak.bond_cov_stock_issue_cninfo()
print(bond_cov_stock_issue_cninfo_df)
```

**标签**: issue, cov, stock, bond, cninfo, 债券, 债券数据

---

#### ak.bond_new_composite_index_cbond

- **描述**: 中国债券信息网-中债指数-中债指数族系-总指数-综合类指数-中债-新综合指数
- **数据源**: https://yield.chinabond.com.cn/cbweb-mn/indices/single_index_query

**输入参数**:
- `indicator` (str)*: indicator="财富"; choice of {"全价", "净价", "财富", "平均市值法久期", "平均现金流法久期", "平均市值法凸性", "平均现金流法凸性", "平均现金流法到期收益率", "平均市值法到期收益率", "平均基点价值", "平均待偿期", "平均派息率", "指数上日总市值", "财富指数涨跌幅", "全价指数涨跌幅", "净价指数涨跌幅", "现券结算量"}
- `period` (str)*: period="总值"; choice of {"总值", "1年以下", "1-3年", "3-5年", "5-7年", "7-10年", "10年以上", "0-3个月", "3-6个月", "6-9个月", "9-12个月", "0-6个月", "6-12个月"}

**输出字段**:
- `date` (object): -
- `value` (float64): 注意单位

**示例代码**:
```python
import akshare as ak

bond_new_composite_index_cbond_df = ak.bond_new_composite_index_cbond(indicator="财富", period="总值")
print(bond_new_composite_index_cbond_df)
```

**标签**: cbond, index, 指数, bond, composite, new, 债券, 债券数据

---

#### ak.bond_composite_index_cbond

- **描述**: 中国债券信息网-中债指数-中债指数族系-总指数-综合类指数-中债-综合指数
- **数据源**: https://yield.chinabond.com.cn/cbweb-mn/indices/single_index_query

**输入参数**:
- `indicator` (str)*: indicator="财富"; choice of {"全价", "净价", "财富", "平均市值法久期", "平均现金流法久期", "平均市值法凸性", "平均现金流法凸性", "平均现金流法到期收益率", "平均市值法到期收益率", "平均基点价值", "平均待偿期", "平均派息率", "指数上日总市值", "财富指数涨跌幅", "全价指数涨跌幅", "净价指数涨跌幅", "现券结算量"}
- `period` (str)*: period="总值"; choice of {"总值", "1年以下", "1-3年", "3-5年", "5-7年", "7-10年", "10年以上", "0-3个月", "3-6个月", "6-9个月", "9-12个月", "0-6个月", "6-12个月"}

**输出字段**:
- `date` (object): -
- `value` (float64): 注意单位

**示例代码**:
```python
import akshare as ak

bond_composite_index_cbond_df = ak.bond_composite_index_cbond(indicator="财富", period="总值")
print(bond_composite_index_cbond_df)
```

**标签**: cbond, index, 指数, bond, composite, 债券, 债券数据

---

### 其他数据 (64 个API)

#### ak.article_oman_rv

- **描述**: 获取 Oxford-Man 已实现波动率数据
- **数据源**: https://realized.oxford-man.ox.ac.uk/data/visualization
- **使用限制**: 单次返回某个指数具体指标的所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="FTSE", 具体指数请查看如下 **已实现波动率指数一览表**
- `index` (str)*: index="rk_th2", 具体指标请查看如下 **已实现波动率指标一览表**

**输出字段**:
- `index` (datetime.datetime): 日期
- `data` (float): 数据

**示例代码**:
```python
import akshare as ak

article_oman_rv_df = ak.article_oman_rv(symbol="FTSE", index="rk_th2")
print(article_oman_rv_df)
```

**标签**: 其他数据, article, rv, oman

---

#### ak.article_rlab_rv

- **描述**: 获取 Risk-Lab 已实现波动率数据
- **数据源**: https://dachxiu.chicagobooth.edu/
- **使用限制**: 单次返回某个指数所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="39693", 某个具体指数 help(article_rlab_rv)

**输出字段**:
- `index` (datetime.datetime): 日期
- `data` (float): 数据

**示例代码**:
```python
import akshare as ak

article_rlab_rv_df = ak.article_rlab_rv(symbol="39693")
print(article_rlab_rv_df)
```

**标签**: 其他数据, article, rlab, rv

---

#### ak.article_ff_crr

- **描述**: 获取 Current Research Returns 多因子数据; 更多信息请访问目标地址
- **数据源**: https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `item` (object): -
- `September 2019` (object): 动态日期
- `Last 3 Months` (object): 动态日期
- `Last 12 Months` (object): 动态日期

**示例代码**:
```python
import akshare as ak

article_ff_crr_df = ak.article_ff_crr()
print(article_ff_crr_df)
```

**标签**: crr, 其他数据, article, ff

---

#### ak.article_epu_index

- **描述**: 国家或地区的经济政策不确定性(EPU)数据
- **数据源**: https://www.policyuncertainty.com/index.html
- **使用限制**: 单次返回某个具体国家或地区的所有月度经济政策不确定性数据

**输入参数**:
- `symbol` (str)*: symbol="China"; 按 **国家和地区一览表** 输入相应参数

**输出字段**:
- `-` (-): 每个国家或地区不同

**示例代码**:
```python
import akshare as ak

article_epu_index_df = ak.article_epu_index(symbol="China")  # 注意单词第一个字母大写
print(article_epu_index_df)
```

**标签**: index, 其他数据, article, epu

---

#### ak.crypto_js_spot

- **描述**: 加密货币实时行情
- **数据源**: https://datacenter.jin10.com/reportType/dc_bitcoin_current
- **使用限制**: 单次返回主流加密货币当前时点行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `市场` (object): -
- `交易品种` (object): -
- `最近报价` (float64): -
- `涨跌额` (float64): -
- `涨跌幅` (float64): -
- `24小时最高` (float64): -
- `24小时最低` (float64): 注意货币币种
- `24小时成交量` (float64): 注意货币币种
- `更新时间` (float64): -

**示例代码**:
```python
import akshare as ak

crypto_js_spot_df = ak.crypto_js_spot()
print(crypto_js_spot_df)
```

**标签**: 其他数据, js, crypto, spot, 行情, 实时

---

#### ak.crypto_bitcoin_hold_report

- **描述**: 比特币持仓报告
- **数据源**: https://datacenter.jin10.com/dc_report?name=bitcoint
- **使用限制**: 单次返回当前时点的比特币持仓报告数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `代码` (object): 日期时间-索引
- `公司名称-英文` (object): -
- `公司名称-中文` (object): -
- `国家/地区` (object): -
- `市值` (float64): -
- `比特币占市值比重` (float64): 注意单位: %
- `持仓成本` (float64): -
- `持仓占比` (float64): 注意单位: %
- `持仓量` (float64): -
- `当日持仓市值` (float64): -
- `查询日期` (object): -
- `公告链接` (object): -
- `分类` (object): -
- `倍数` (float64): -

**示例代码**:
```python
import akshare as ak

crypto_bitcoin_hold_report_df = ak.crypto_bitcoin_hold_report()
print(crypto_bitcoin_hold_report_df)
```

**标签**: report, 其他数据, hold, crypto, bitcoin

---

#### ak.crypto_bitcoin_cme

- **描述**: 芝加哥商业交易所-比特币成交量报告
- **数据源**: https://datacenter.jin10.com/reportType/dc_cme_btc_report
- **使用限制**: 单次返回指定交易日的比特币成交量报告数据

**输入参数**:
- `date` (str)*: date="20230830"

**输出字段**:
- `商品` (object): -
- `类型` (object): -
- `电子交易合约` (int64): -
- `场内成交合约` (float64): -
- `场外成交合约` (int64): -
- `成交量` (int64): -
- `未平仓合约` (int64): -
- `持仓变化` (int64): -

**示例代码**:
```python
import akshare as ak

crypto_bitcoin_cme_df = ak.crypto_bitcoin_cme(date="20230830")
print(crypto_bitcoin_cme_df)
```

**标签**: cme, 其他数据, bitcoin, crypto

---

#### ak.migration_area_baidu

- **描述**: 百度-百度地图慧眼-百度迁徙-迁入/迁出地数据接口
- **数据源**: https://qianxi.baidu.com/?from=shoubai#city=0
- **使用限制**: 单次返回前 100 个城市的数据

**输入参数**:
- `area` (str)*: area="乌鲁木齐市", 输入需要查询的省份或者城市, 都需要用全称, 比如: "浙江省", "乌鲁木齐市"
- `indicator` (str)*: indicator="move_in", 返回迁入地详情, indicator="move_out", 返回迁出地详情
- `date` (str)*: date="20230922", 需要滞后一天

**输出字段**:
- `city_name` (object): 城市名称
- `province_name` (object): 所属省份
- `value` (float64): 迁徙规模, 比例

**示例代码**:
```python
import akshare as ak

migration_area_baidu_df = ak.migration_area_baidu(area="重庆市", indicator="move_in", date="20230922")
print(migration_area_baidu_df)
```

**标签**: 其他数据, area, migration, baidu

---

#### ak.migration_scale_baidu

- **描述**: 百度-百度地图慧眼-百度迁徙-迁徙规模
- **数据源**: https://qianxi.baidu.com/?from=shoubai#city=0
- **使用限制**: 单次返回所有迁徙规模数据

**输入参数**:
- `area` (str)*: area="广州市", 输入需要查询的省份或者城市, 都需要用全称, 比如: "浙江省", "乌鲁木齐市"
- `indicator` (str)*: indicator="move_in", 返回迁入地详情, indicator="move_out", 返回迁出地详情

**输出字段**:
- `日期` (object): -
- `迁徙规模指数` (float64): 定义参见百度

**示例代码**:
```python
import akshare as ak

migration_scale_baidu_df = ak.migration_scale_baidu(area="广州市", indicator="move_in")
print(migration_scale_baidu_df)
```

**标签**: scale, 其他数据, migration, baidu

---

#### ak.hf_sp_500

- **描述**: 获取标普 500 指数的分钟数据, 由于数据量比较大, 需要等待, 由于服务器在国外, 建议使用代理访问
- **数据源**: https://github.com/FutureSharks/financial-data

**输入参数**:
- `year` (str)*: year="2017"; 只能获取 **2012-2018** 年的数据

**输出字段**:
- `date` (object): 日期时间
- `open` (float64): 开盘价
- `high` (float64): 最高价
- `low` (float64): 最低价
- `close` (float64): 收盘价

**示例代码**:
```python
import akshare as ak

hf_sp_500_df = ak.hf_sp_500(year="2017")
print(hf_sp_500_df)
```

**标签**: 500, 其他数据, sp, 指数, hf

---

#### ak.nlp_ownthink

- **描述**: 思知-知识图谱的接口, 以此来查询知识图谱数据
- **数据源**: https://ownthink.com/
- **使用限制**: 单次返回查询的数据结果

**输入参数**:
- `word` (str)*: word="人工智能"
- `indicator` (str)*: indicator="entity"; Please refer **Indicator Info** table

**输出字段**:
- `-` (str): 结果

**示例代码**:
```python
import akshare as ak

nlp_ownthink_df = ak.nlp_ownthink(word="人工智能", indicator="entity")
print(nlp_ownthink_df)
```

**标签**: ownthink, 其他数据, nlp

---

#### ak.nlp_answer

- **描述**: 思知-对话机器人的接口, 以此来进行智能问答
- **数据源**: https://ownthink.com/robot.html
- **使用限制**: 单次返回查询的数据结果

**输入参数**:
- `question` (str)*: question="姚明的身高"

**输出字段**:
- `-` (str): 答案

**示例代码**:
```python
import akshare as ak

nlp_answer_df = ak.nlp_answer(question="姚明的身高")
print(nlp_answer_df)
```

**标签**: answer, 其他数据, nlp

---

#### ak.car_market_total_cpca

- **描述**: 乘联会-统计数据-总体市场
- **数据源**: http://data.cpcadata.com/TotalMarket
- **使用限制**: 单次返回指定 symbol 和 indicator 的数据

**输入参数**:
- `symbol` (str)*: symbol="狭义乘用车"; choice of {"狭义乘用车", "广义乘用车"}
- `indicator` (str)*: indicator="产量"; choice of {"产量", "批发", "零售", "出口"}

**输出字段**:
- `月份` (object): -
- `{前一个年份}年` (float64): 注意单位: 万辆
- `{当前年份}年` (float64): 注意单位: 万辆

**示例代码**:
```python
import akshare as ak

car_market_total_cpca_df = ak.car_market_total_cpca(symbol="狭义乘用车", indicator="产量")
print(car_market_total_cpca_df)
```

**标签**: total, 其他数据, cpca, market, car

---

#### ak.car_market_man_rank_cpca

- **描述**: 乘联会-统计数据-厂商排名
- **数据源**: http://data.cpcadata.com/ManRank
- **使用限制**: 单次返回指定 symbol 和 indicator 的数据

**输入参数**:
- `symbol` (str)*: symbol="狭义乘用车-单月"; choice of {"狭义乘用车-单月", "狭义乘用车-累计", "广义乘用车-单月", "广义乘用车-累计"}
- `indicator` (str)*: indicator="批发"; choice of {"批发", "零售"}

**输出字段**:
- `月份` (object): -
- `{前一个年份}年` (float64): 注意单位: 万辆
- `{当前年份}年` (float64): 注意单位: 万辆

**示例代码**:
```python
import akshare as ak

car_market_man_rank_cpca_df = ak.car_market_man_rank_cpca(symbol="狭义乘用车-单月", indicator="批发")
print(car_market_man_rank_cpca_df)
```

**标签**: 其他数据, rank, cpca, man, market, car

---

#### ak.car_market_cate_cpca

- **描述**: 乘联会-统计数据-车型大类
- **数据源**: http://data.cpcadata.com/CategoryMarket
- **使用限制**: 单次返回指定 symbol 和 indicator 的数据

**输入参数**:
- `symbol` (str)*: symbol="轿车"; choice of {"轿车", "MPV", "SUV", "占比"}
- `indicator` (str)*: indicator="批发"; choice of {"批发", "零售"}

**输出字段**:
- `月份` (object): -
- `{前一个年份}年` (float64): 注意单位: 万辆
- `{当前年份}年` (float64): 注意单位: 万辆

**示例代码**:
```python
import akshare as ak

car_market_cate_cpca_df = ak.car_market_cate_cpca(symbol="轿车", indicator="批发")
print(car_market_cate_cpca_df)
```

**标签**: 其他数据, cate, cpca, market, car

---

#### ak.car_market_country_cpca

- **描述**: 乘联会-统计数据-国别细分市场
- **数据源**: http://data.cpcadata.com/CountryMarket
- **使用限制**: 单次返回指定 symbol 和 indicator 的数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `月份` (object): -
- `自主` (float64): 注意单位: 万辆
- `德系` (float64): 注意单位: 万辆
- `日系` (float64): 注意单位: 万辆
- `法系` (float64): 注意单位: 万辆
- `美系` (float64): 注意单位: 万辆
- `韩系` (float64): 注意单位: 万辆
- `其他欧系` (float64): 注意单位: 万辆

**示例代码**:
```python
import akshare as ak

car_market_country_cpca_df = ak.car_market_country_cpca()
print(car_market_country_cpca_df)
```

**标签**: 其他数据, cpca, market, car, country

---

#### ak.car_market_segment_cpca

- **描述**: 乘联会-统计数据-级别细分市场
- **数据源**: http://data.cpcadata.com/SegmentMarket
- **使用限制**: 单次返回指定 symbol 的数据

**输入参数**:
- `symbol` (str)*: symbol="轿车"; choice of {"轿车", "MPV", "SUV"}

**输出字段**:
- `月份` (object): -
- `A00` (float64): 注意单位: 万辆
- `A0` (float64): 注意单位: 万辆
- `A` (float64): 注意单位: 万辆
- `B` (float64): 注意单位: 万辆
- `C` (float64): 注意单位: 万辆

**示例代码**:
```python
import akshare as ak

car_market_segment_cpca_df = ak.car_market_segment_cpca(symbol="轿车")
print(car_market_segment_cpca_df)
```

**标签**: 其他数据, cpca, market, car, segment

---

#### ak.car_market_fuel_cpca

- **描述**: 乘联会-统计数据-车型大类
- **数据源**: http://data.cpcadata.com/FuelMarket
- **使用限制**: 单次返回指定 symbol 的数据

**输入参数**:
- `symbol` (str)*: symbol="整体市场"; choice of {"整体市场", "销量占比-PHEV-BEV", "销量占比-ICE-NEV"}

**输出字段**:
- `月份` (object): -
- `{前一个年份}年` (float64): 注意单位: 万辆
- `{当前年份}年` (float64): 注意单位: 万辆

**示例代码**:
```python
import akshare as ak

car_market_fuel_cpca_df = ak.car_market_fuel_cpca()
print(car_market_fuel_cpca_df)
```

**标签**: 其他数据, cpca, market, car, fuel

---

#### ak.car_sale_rank_gasgoo

- **描述**: 盖世汽车资讯的汽车销量排行榜数据
- **数据源**: https://i.gasgoo.com/data/ranking
- **使用限制**: 单次返回指定 symbol 和 date 的汽车销量排行榜数据

**输入参数**:
- `symbol` (str)*: symbol="车型榜"; choice of {"车企榜", "品牌榜", "车型榜"}
- `date` (str)*: date="202104"; 指定到月份即可

**输出字段**:
- `品牌` (object): -
- `{当前年份}-{当前月份}` (int64): -
- `{当前月份}月同比` (object): 注意单位: %
- `{当前月份}月环比` (object): 注意单位: %
- `{年份}-1到{当前年份}` (int64): -
- `{前一年年份}-1到{当前年份}` (float64): -
- `{前二年年份}-1到{当前年份}` (float64): -

**示例代码**:
```python
import akshare as ak

car_sale_rank_gasgoo_df = ak.car_sale_rank_gasgoo(symbol="品牌榜", date="202311")
print(car_sale_rank_gasgoo_df)
```

**标签**: gasgoo, sale, 其他数据, rank, car

---

#### ak.news_cctv

- **描述**: 新闻联播文字稿, 数据区间从 20160330-至今
- **数据源**: https://tv.cctv.com/lm/xwlb
- **使用限制**: 单次返回指定日期新闻联播文字稿数据

**输入参数**:
- `date` (str)*: date="20240424";  20160330-至今

**输出字段**:
- `date` (object): 新闻日期
- `title` (object): 新闻标题
- `content` (object): 新闻内容

**示例代码**:
```python
import akshare as ak

news_cctv_df = ak.news_cctv(date="20240424")
print(news_cctv_df)
```

**标签**: cctv, 其他数据, news

---

#### ak.sunrise_daily

- **描述**: 中国各大城市-日出和日落时间, 数据区间从 19990101-至今, 推荐使用代理访问
- **数据源**: https://www.timeanddate.com/sun/china/
- **使用限制**: 单次返回指定日期和指定城市的数据

**输入参数**:
- `date` (str)*: date="20240428"
- `city` (str)*: city="beijing"; 注意输入的城市的拼音

**输出字段**:
- `date` (object): 日期
- `Sunrise` (object): 日出
- `Sunset` (object): 日落
- `Length` (object): Daylength-Length
- `Difference` (object): Daylength-Difference
- `Start` (object): Astronomical Twilight-Start
- `End` (object): Astronomical Twilight-End
- `Start.1` (object): Nautical Twilight-Start
- `End.1` (object): Nautical Twilight-End
- `Start.2` (object): Civil Twilight-Start
- `End.2` (object): Civil Twilight-End
- `Time` (object): Solar Noon-Time
- `Mil. km` (object): Solar Noon-Mil. km

**示例代码**:
```python
import akshare as ak

sunrise_daily_df = ak.sunrise_daily(date="20240428", city="beijing")
print(sunrise_daily_df)
```

**标签**: 其他数据, sunrise, daily

---

#### ak.sunrise_monthly

- **描述**: 中国各大城市-日出和日落时间, 数据区间从 19990101-至今, 推荐使用代理访问
- **数据源**: https://www.timeanddate.com/sun/china/
- **使用限制**: 单次返回指定日期所在月份每天的数据, 如果是未来日期则为预测值

**输入参数**:
- `date` (str)*: date="20240428"
- `city` (str)*: city="beijing"; 注意输入的城市的拼音

**输出字段**:
- `date` (object): 日期-索引; XXXX-XX 格式
- `feb` (object): 月份简称-随月份变化
- `Sunrise` (object): 日出
- `Sunset` (object): 日落
- `Length` (object): Daylength-Length
- `Difference` (object): Daylength-Difference
- `Start` (object): Astronomical Twilight-Start
- `End` (object): Astronomical Twilight-End
- `Start.1` (object): Nautical Twilight-Start
- `End.1` (object): Nautical Twilight-End
- `Start.2` (object): Civil Twilight-Start
- `End.2` (object): Civil Twilight-End
- `Time` (object): Solar Noon-Time
- `Mil. km` (object): Solar Noon-Mil. km

**示例代码**:
```python
import akshare as ak

sunrise_monthly_df = ak.sunrise_monthly(date="20240428", city="beijing")
print(sunrise_monthly_df)
```

**标签**: 其他数据, sunrise, monthly

---

#### ak.air_quality_hebei

- **描述**: 河北省实时空气质量数据
- **数据源**: http://218.11.10.130:8080/#/application/home
- **使用限制**: 单次返回所有城市数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `城市` (object): 城市名称
- `区域` (object): 城市下属行政区域
- `监测点` (object): 监测站点名称
- `时间` (object): 监测时间
- `AQI` (float64): 空气质量指数
- `空气质量等级` (object): 空气质量级别(优、良等)
- `首要污染物` (object): 主要污染物
- `经度` (float64): 监测站点经度
- `纬度` (float64): 监测站点纬度
- `PM10_IAQI` (float64): PM10空气质量分指数
- `PM10_浓度` (float64): PM10浓度值
- `PM2.5_IAQI` (float64): PM2.5空气质量分指数
- `PM2.5_浓度` (float64): PM2.5浓度值
- `一氧化碳_IAQI` (float64): CO空气质量分指数
- `一氧化碳_浓度` (float64): CO浓度值
- `二氧化氮_IAQI` (float64): NO2空气质量分指数
- `二氧化氮_浓度` (float64): NO2浓度值
- `二氧化硫_IAQI` (float64): SO2空气质量分指数
- `二氧化硫_浓度` (float64): SO2浓度值
- `臭氧1小时_IAQI` (float64): O3 1小时空气质量分指数
- `臭氧1小时_浓度` (float64): O3 1小时浓度值
- `臭氧8小时_IAQI` (float64): O3 8小时空气质量分指数
- `臭氧8小时_浓度` (float64): O3 8小时浓度值

**示例代码**:
```python
import akshare as ak

air_quality_hebei_df = ak.air_quality_hebei()
print(air_quality_hebei_df)
```

**标签**: quality, 其他数据, air, hebei, 实时

---

#### ak.air_city_table

- **描述**: 所有能获取空气质量数据的城市表
- **数据源**: https://www.aqistudy.cn/
- **使用限制**: 单次返回所有可以获取的城市表数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `省份` (object): -
- `城市` (object): -
- `AQI` (float64): -
- `空气质量` (object): -
- `PM2.5浓度` (object): -
- `首要污染物` (object): -

**示例代码**:
```python
import akshare as ak

air_city_table_df = ak.air_city_table()
print(air_city_table_df)
```

**标签**: air, 其他数据, table, city

---

#### ak.air_quality_hist

- **描述**: 指定城市和数据频率下并且在指定时间段内的空气质量数据
- **数据源**: https://www.zq12369.com/
- **使用限制**: 单次返回所有的数据, 在提取一小时频率数据时请注意时间跨度不宜过长, 提取日频率数据的早年数据请分段提取

**输入参数**:
- `city` (str)*: city="北京"; 调用 ak.air_city_table() 接口获取所有城市列表
- `period` (str)*: period="day"; "hour": 每小时一个数据, 由于数据量比较大, 下载较慢; "day": 每天一个数据; "month": 每个月一个数据
- `start_date` (str)*: start_date="20200320"; 注意 **start_date** 和 **end_date** 跨度不宜过长
- `end_date` (str)*: end_date="20200427"; 注意 **start_date** 和 **end_date** 跨度不宜过长

**输出字段**:
- `time` (object): 日期时间索引
- `aqi` (object): AQI
- `pm2_5` (float64): PM2.5
- `pm10` (object): PM10
- `co` (float64): CO
- `no2` (object): NO2
- `o3` (object): O3
- `so2` (object): SO2
- `complexindex` (object): 综合指数
- `rank` (object): 排名
- `primary_pollutant` (object): 主要污染物
- `temp` (object): 温度
- `humi` (object): 湿度
- `windlevel` (object): 风级
- `winddirection` (object): 风向
- `weather` (object): 天气

**示例代码**:
```python
import akshare as ak

air_quality_hist_df = ak.air_quality_hist(city="北京", period="hour", start_date="20200425", end_date="20200427")
print(air_quality_hist_df)
```

**标签**: air, quality, 其他数据, hist

---

#### ak.air_quality_rank

- **描述**: 获取指定 date 时间点上所有城市(168个)的空气质量数据
- **数据源**: https://www.zq12369.com/environment.php
- **使用限制**: 单次返回所有的数据

**输入参数**:
- `date` (str)*: date=""; "": 当前时刻空气质量排名, 默认; "20200312": 当日空气质量排名; "202003": 当月空气质量排名; "2019": 当年空气质量排名;

**输出字段**:
- `降序` (str): 排名
- `省份` (str): -
- `城市` (str): -
- `AQI` (float): -
- `空气质量` (str): -
- `PM2.5浓度` (str): -
- `首要污染物` (str): -

**示例代码**:
```python
import akshare as ak

air_quality_rank_df = ak.air_quality_rank(date="")
print(air_quality_rank_df)
```

**标签**: air, quality, 其他数据, rank

---

#### ak.air_quality_watch_point

- **描述**: 获取每个城市的所有空气质量监测点的数据
- **数据源**: https://www.zq12369.com/environment.php
- **使用限制**: 单次返回指定城市指定日期区间的所有监测点的空气质量数据

**输入参数**:
- `city` (object)*: city="杭州"; 调用 ak.air_city_table() 接口获取所有城市列表
- `start_date` (object)*: start_date="2018-01-01"
- `end_date` (object)*: end_date="2020-04-27"

**输出字段**:
- `pointname` (object): 监测点名称
- `aqi` (float64): AQI
- `pm2_5` (float64): PM2.5
- `pm10` (float64): PM10
- `no2` (float64): NO2
- `so2` (float64): SO2
- `o3` (float64): O3
- `co` (float64): CO

**示例代码**:
```python
import akshare as ak

air_quality_watch_point_df = ak.air_quality_watch_point(city="杭州", start_date="2018-01-01", end_date="2020-04-27")
print(air_quality_watch_point_df)
```

**标签**: watch, quality, 其他数据, point, air

---

#### ak.fortune_rank

- **描述**: 指定年份财富世界 500 强公司排行榜
- **数据源**: https://www.fortunechina.com/fortune500/node_65.htm
- **使用限制**: 单次返回某一个年份的所有历史数据

**输入参数**:
- `year` (str)*: year="2023"

**输出字段**:
- `-` (-): 以当年的数据为准, 输出的字段不一

**示例代码**:
```python
import akshare as ak

fortune_rank_df = ak.fortune_rank(year="2023")
print(fortune_rank_df)
```

**标签**: 其他数据, rank, fortune

---

#### ak.forbes_rank

- **描述**: 福布斯中国-榜单数据, 一共 87 个指标的数据可以获取
- **数据源**: https://www.forbeschina.com/lists
- **使用限制**: 单次返回指定 symbol 的数据

**输入参数**:
- `symbol` (str)*: symbol="2020年福布斯中国400富豪榜"; 参考 **福布斯中国指标一览表**, 也可以访问 https://www.forbeschina.com/lists 获取所需要的 symbol

**输出字段**:
- `排名` (str): -
- `-` (-): 根据不同的 symbol 而异

**示例代码**:
```python
import akshare as ak

forbes_rank_df = ak.forbes_rank(symbol="2020福布斯中国400富豪榜")
print(forbes_rank_df)
```

**标签**: 其他数据, rank, forbes

---

#### ak.xincaifu_rank

- **描述**: 新财富 500 富豪榜, 从 2003 年至今
- **数据源**: http://www.xcf.cn/zhuanti/ztzz/hdzt1/500frb/index.html
- **使用限制**: 单次返回指定年份的富豪榜数据

**输入参数**:
- `year` (str)*: year="2020"; 从 2003 年至今

**输出字段**:
- `排名` (int64): -
- `财富` (float64): 注意单位: 亿元
- `姓名` (object): -
- `主要公司` (object): -
- `相关行业` (object): -
- `公司总部` (object): -
- `性别` (object): -
- `年龄` (object): -
- `年份` (int64): -

**示例代码**:
```python
import akshare as ak

xincaifu_rank_df = ak.xincaifu_rank(year="2022")
print(xincaifu_rank_df)
```

**标签**: 其他数据, rank, xincaifu

---

#### ak.hurun_rank

- **描述**: 胡润百富榜单；富豪榜系列，创业系列，500强系列，特色系列
- **数据源**: https://www.hurun.net/zh-CN/Rank/HsRankDetails?num=QWDD234E
- **使用限制**: 单次返回指定 indicator 和 year 的榜单数据

**输入参数**:
- `indicator` (str)*: indicator="胡润百富榜"; choice of {"胡润百富榜", "胡润全球富豪榜", "胡润印度榜", "胡润全球独角兽榜", "全球瞪羚企业榜", "胡润Under30s创业领袖榜", "胡润世界500强", "胡润艺术榜"}
- `year` (str)*: year="2020"; choice of {"胡润百富榜": "2014-至今", "胡润全球富豪榜": "2019-至今", "胡润印度榜": "2018-至今", "胡润全球独角兽榜": "2019-至今", "全球瞪羚企业榜": "2021-至今", "胡润Under30s创业领袖榜": "2019-至今", "胡润世界500强": "2020-至今", "胡润艺术榜": "2019-至今"}

**输出字段**:
- `排名` (int64): -
- `财富` (float64): 注意单位: 亿元
- `姓名` (object): -
- `企业` (object): -
- `行业` (object): -

**示例代码**:
```python
import akshare as ak

hurun_rank_df = ak.hurun_rank(indicator="胡润百富榜", year="2023")
print(hurun_rank_df)
```

**标签**: 其他数据, hurun, rank

---

#### ak.movie_boxoffice_realtime

- **描述**: 当前时刻的实时电影票房数据, 每 5 分钟更新一次数据, 实时票房包含今天未开映场次已售出的票房
- **数据源**: https://ys.endata.cn/BoxOffice/Movie
- **使用限制**: 当前时刻的实时票房数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `排序` (int64): 票房排名
- `影片名称` (object): -
- `实时票房` (float64): 注意单位: 万
- `票房占比` (float64): 注意单位: %
- `上映天数` (int64): -
- `累计票房` (float64): 注意单位: 万

**示例代码**:
```python
import akshare as ak

movie_boxoffice_realtime_df = ak.movie_boxoffice_realtime()
print(movie_boxoffice_realtime_df)
```

**标签**: 其他数据, boxoffice, movie, 实时, realtime

---

#### ak.movie_boxoffice_daily

- **描述**: 指定日期的电影票房数据, 每日 10:30, 12:30更新日票房，16:30 同时补充前 7 日票房
- **数据源**: https://www.endata.com.cn/BoxOffice/BO/Day/index.html
- **使用限制**: 只能指定最近的日期

**输入参数**:
- `date` (str)*: date="20240219"; 只能选择最近的日期

**输出字段**:
- `排序` (int64): 票房排名
- `影片名称` (object): -
- `单日票房` (int64): 注意单位: 万
- `环比变化` (float64): 注意单位: %
- `累计票房` (int64): 注意单位: 万
- `平均票价` (int64): 注意单位: 元
- `场均人次` (int64): -
- `口碑指数` (float64): -
- `上映天数` (int64): -

**示例代码**:
```python
import akshare as ak

movie_boxoffice_daily_df = ak.movie_boxoffice_daily(date="20240219")
print(movie_boxoffice_daily_df)
```

**标签**: movie, 其他数据, boxoffice, daily

---

#### ak.movie_boxoffice_weekly

- **描述**: 指定日期所在完整周的票房数据, 影片周票房数据初始更新周期为每周二，下周二补充数据
- **数据源**: https://www.endata.com.cn/BoxOffice/BO/Week/oneWeek.html
- **使用限制**: 指定日期所在完整周的票房数据

**输入参数**:
- `date` (str)*: date="20240218"; 指定日期所在周必须已经完整

**输出字段**:
- `排序` (int64): 票房排名
- `影片名称` (object): -
- `排名变化` (int64): -
- `单周票房` (int64): 注意单位: 万
- `环比变化` (int64): 注意单位: %
- `累计票房` (int64): 注意单位: 万
- `平均票价` (int64): -
- `场均人次` (int64): -
- `口碑指数` (float64): -
- `上映天数` (int64): -

**示例代码**:
```python
import akshare as ak

movie_boxoffice_weekly_df = ak.movie_boxoffice_weekly(date="20240218")
print(movie_boxoffice_weekly_df)
```

**标签**: movie, 其他数据, boxoffice, weekly

---

#### ak.movie_boxoffice_monthly

- **描述**: 获取指定日期所在月份的票房数据, 每月5号更新上月票房，并补充之前两个月票房
- **数据源**: https://www.endata.com.cn/BoxOffice/BO/Month/oneMonth.html
- **使用限制**: 指定日期所在月份的票房数据, 只能获取最近月份的数据

**输入参数**:
- `date` (str)*: date="20201019"; 输入具体的日期即可

**输出字段**:
- `排序` (int64): 票房排名
- `影片名称` (object): -
- `单月票房` (int64): 注意单位: 万
- `月度占比` (float64): 注意单位: %
- `平均票价` (int64): -
- `场均人次` (int64): -
- `上映日期` (object): -
- `口碑指数` (float64): -
- `月内天数` (float64): -

**示例代码**:
```python
import akshare as ak

movie_boxoffice_monthly_df = ak.movie_boxoffice_monthly(date="20240218")
print(movie_boxoffice_monthly_df)
```

**标签**: movie, 其他数据, boxoffice, monthly

---

#### ak.movie_boxoffice_yearly

- **描述**: 指定日期所在年度的票房数据
- **数据源**: https://www.endata.com.cn/BoxOffice/BO/Year/index.html
- **使用限制**: 指定日期所在年度的票房数据, 只能获取最近年度的数据

**输入参数**:
- `date` (str)*: date="20240218"; 输入具体的日期即可

**输出字段**:
- `排序` (int64): 票房排名
- `影片名称` (object): -
- `类型` (object): -
- `总票房` (int64): 注意单位: 万
- `平均票价` (int64): -
- `场均人次` (float64): -
- `国家及地区` (object): -
- `上映日期` (object): -

**示例代码**:
```python
import akshare as ak

movie_boxoffice_yearly_df = ak.movie_boxoffice_yearly(date="20240218")
print(movie_boxoffice_yearly_df)
```

**标签**: movie, yearly, 其他数据, boxoffice

---

#### ak.movie_boxoffice_yearly_first_week

- **描述**: 指定日期所在年度的年度首周票房数据
- **数据源**: https://www.endata.com.cn/BoxOffice/BO/Year/firstWeek.html
- **使用限制**: 指定日期所在年度的年度首周票房数据, 只能获取最近年度的数据

**输入参数**:
- `date` (str)*: date="20201018"; 输入具体的日期即可

**输出字段**:
- `排序` (int64): 票房排名
- `影片名称` (object): -
- `类型` (object): -
- `首周票房` (int64): 注意单位: 万
- `占总票房比重` (int64): 注意单位: %
- `场均人次` (int64): -
- `国家及地区` (object): -
- `上映日期` (object): -
- `首周天数` (int64): -

**示例代码**:
```python
import akshare as ak

movie_boxoffice_yearly_first_week_df = ak.movie_boxoffice_yearly_first_week(date="20201018")
print(movie_boxoffice_yearly_first_week_df)
```

**标签**: 其他数据, boxoffice, movie, yearly, first, week

---

#### ak.movie_boxoffice_cinema_daily

- **描述**: 指定日期的每日各影院的票房数据
- **数据源**: https://www.endata.com.cn/BoxOffice/BO/Cinema/day.html
- **使用限制**: 指定日期各影院的票房数据, 注意当前日期的数据需要第二日才可以获取

**输入参数**:
- `date` (str)*: date="20240219"; 输入具体的日期即可

**输出字段**:
- `排序` (int64): 票房排名
- `影院名称` (object): -
- `单日票房` (float64): 注意单位: 元
- `单日场次` (int64): -
- `场均人次` (float64): -
- `场均票价` (float64): -
- `上座率` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

movie_boxoffice_cinema_daily_df = ak.movie_boxoffice_cinema_daily(date="20240219")
print(movie_boxoffice_cinema_daily_df)
```

**标签**: 其他数据, boxoffice, daily, movie, cinema

---

#### ak.movie_boxoffice_cinema_weekly

- **描述**: 指定日期的完整周各影院的票房数据
- **数据源**: https://www.endata.com.cn/BoxOffice/BO/Cinema/week.html
- **使用限制**: 指定日期的完整周各影院的票房数据, 注意当前日期的数据只能返回上周的数据

**输入参数**:
- `date` (str)*: date="20240219"; 输入具体的日期即可

**输出字段**:
- `排序` (int64): 票房排名
- `影院名称` (object): -
- `当周票房` (float64): 注意单位: 万
- `单银幕票房` (float64): 注意单位: 元
- `场均人次` (float64): -
- `单日单厅票房` (float64): -
- `单日单厅场次` (float64): -

**示例代码**:
```python
import akshare as ak

movie_boxoffice_cinema_weekly_df = ak.movie_boxoffice_cinema_weekly(date="20240219")
print(movie_boxoffice_cinema_weekly_df)
```

**标签**: weekly, 其他数据, boxoffice, movie, cinema

---

#### ak.video_tv

- **描述**: 艺恩-视频放映-电视剧集
- **数据源**: https://www.endata.com.cn/Video/index.html
- **使用限制**: 返回前一日的电视剧播映数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `排序` (int64): -
- `名称` (object): -
- `类型` (object): -
- `播映指数` (float64): -
- `媒体热度` (float64): -
- `用户热度` (float64): -
- `好评度` (float64): -
- `观看度` (float64): -
- `统计日期` (float64): -

**示例代码**:
```python
import akshare as ak

video_tv_df = ak.video_tv()
print(video_tv_df)
```

**标签**: video, 其他数据, tv

---

#### ak.video_variety_show

- **描述**: 艺恩-视频放映-综艺节目
- **数据源**: https://www.endata.com.cn/Video/index.html
- **使用限制**: 返回前一日的综艺播映数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `排序` (int64): -
- `名称` (object): -
- `类型` (object): -
- `播映指数` (float64): -
- `媒体热度` (float64): -
- `用户热度` (float64): -
- `好评度` (float64): -
- `观看度` (float64): -
- `统计日期` (float64): -

**示例代码**:
```python
import akshare as ak

video_variety_show_df = ak.video_variety_show()
print(video_variety_show_df)
```

**标签**: video, 其他数据, variety, show

---

#### ak.business_value_artist

- **描述**: 艺恩-艺人-艺人商业价值
- **数据源**: https://www.endata.com.cn/Marketing/Artist/business.html
- **使用限制**: 返回当前的艺人商业价值数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `排名` (int64): -
- `艺人` (object): -
- `商业价值` (float64): 商业价值由专业度，关注度，预测热度加权汇总计算后得出，分值范围0~100，综合反映明星作品、代言表现、近期热度及舆情口碑。
- `专业热度` (float64): 艺人专业热度主要表现艺人历史作品及品牌代言的效果情况，参与计算的指标维度包括历史主演电影票房表现，历史主演视频节目播映热度，电影作品豆瓣评分，作品相关微博内容评论正负向，历史代言品牌数量，品牌热度，艺人获奖数量。
- `关注热度` (float64): 艺人关注热度主要表现艺人网络中的舆情声量，参与计算的指标维度包括百度搜索指数，百度新闻数量，今日头条新闻数，微博转发量，微博评论量，微博点赞量，微博粉丝数量，贴吧关注数量，微博话题数量。
- `预测热度` (float64): 预测热度的数值反映明星的未来发展潜力，包括粉丝增长规模，作品口碑以及未来作品预测。
- `美誉度` (float64): 根据艺人近三年参演电影、视频作品在豆瓣等平台的评分、微博正向评价，以及微博好评率等指标综合加权得出。
- `统计日期` (object): -

**示例代码**:
```python
import akshare as ak

business_value_artist_df = ak.business_value_artist()
print(business_value_artist_df)
```

**标签**: business, 其他数据, artist, value

---

#### ak.online_value_artist

- **描述**: 艺恩-艺人-艺人流量价值
- **数据源**: https://www.endata.com.cn/Marketing/Artist/business.html
- **使用限制**: 返回当前的艺人流量价值数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `排名` (int64): -
- `艺人` (object): -
- `流量价值` (float64): 流量价值由专业度，关注度，预测热度，带货力加权汇总计算后得出，分值范围0~100，在商业价值的基础上增加了明星近期热度及带货力的权重。
- `专业热度` (float64): 艺人专业热度主要表现艺人历史作品及品牌代言的效果情况，参与计算的指标维度包括历史主演电影票房表现，历史主演视频节目播映热度，电影作品豆瓣评分，作品相关微博内容评论正负向，历史代言品牌数量，品牌热度，艺人获奖数量。
- `关注热度` (float64): 艺人关注热度主要表现艺人网络中的舆情声量，参与计算的指标维度包括百度搜索指数，百度新闻数量，今日头条新闻数，微博转发量，微博评论量，微博点赞量，微博粉丝数量，贴吧关注数量，微博话题数量。
- `预测热度` (float64): 预测热度的数值反映明星的未来发展潜力，包括粉丝增长规模，作品口碑以及未来作品预测。
- `带货力` (float64): 带货力的数值代表艺人的带货号召力，包括艺人的铁杆粉丝规模，超话粉丝规模。
- `统计日期` (object): -

**示例代码**:
```python
import akshare as ak

online_value_artist_df = ak.online_value_artist()
print(online_value_artist_df)
```

**标签**: 其他数据, artist, online, value

---

#### ak.cost_living

- **描述**: 世界各大城市生活成本数据
- **数据源**: https://expatistan.com/cost-of-living/index
- **使用限制**: 返回当前时点所有数据

**输入参数**:
- `symbol` (str)*: symbol="world", 默认, 返回所有城市数据, 其他城市请查看 **城市一览表**

**输出字段**:
- `rank` (object): 排名
- `city` (object): 城市名称
- `index` (int64): 价格指数

**示例代码**:
```python
import akshare as ak

cost_living_df = ak.cost_living(symbol="world")
print(cost_living_df)
```

**标签**: 其他数据, living, cost

---

#### ak.stock_js_weibo_report

- **描述**: 微博舆情报告中近期受关注的股票
- **数据源**: https://datacenter.jin10.com/market
- **使用限制**: 单次返回指定时间内微博舆情报告中近期受关注的股票

**输入参数**:
- `time_period` (str)*: time_period="CNHOUR12"; 详见下表**time_period参数一览表**, 可通过调用 **stock_js_weibo_nlp_time** 获取

**输出字段**:
- `name` (str): 股票名称
- `rate` (str): 人气排行指数

**示例代码**:
```python
import akshare as ak

stock_js_weibo_report_df = ak.stock_js_weibo_report(time_period="CNHOUR12")
print(stock_js_weibo_report_df)
```

**标签**: report, stock, 其他数据, js, weibo, 股票

---

#### ak.index_bloomberg_billionaires

- **描述**: 彭博亿万富豪指数, 全球前 500 名; 该接口需要使用代理访问
- **数据源**: https://www.bloomberg.com/billionaires/
- **使用限制**: 单次返回所有数据彭博亿万富豪排名数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `rank` (str): Rank
- `name` (str): Name
- `total_net_worth` (str): Total net worth
- `last_change` (str): $ Last change
- `YTD_change` (str): $ YTD change
- `country` (str): Country
- `industry` (str): Industry

**示例代码**:
```python
import akshare as ak

index_bloomberg_billionaires_df = ak.index_bloomberg_billionaires()
print(index_bloomberg_billionaires_df)
```

**标签**: billionaires, index, 其他数据, 指数, bloomberg

---

#### ak.index_bloomberg_billionaires_hist

- **描述**: 按照年份查询彭博亿万富豪指数; 该接口需要使用代理访问
- **数据源**: https://stats.areppim.com/stats/links_billionairexlists.htm
- **使用限制**: 单次返回当年所有数据彭博亿万富豪排名数据

**输入参数**:
- `year` (str)*: year="2021"; choice of {"2021", "2019", "2018", ...}

**输出字段**:
- `rank` (str): Rank
- `name` (str): Name
- `total_net_worth` (str): Total net worth
- `last_change` (str): $ Last change
- `YTD_change` (str): $ YTD change
- `country` (str): Country
- `industry` (str): Industry
- `age` (str): Age

**示例代码**:
```python
import akshare as ak

index_bloomberg_billionaires_hist_df=ak.index_bloomberg_billionaires_hist(year='2019')
print(index_bloomberg_billionaires_hist_df)
```

**标签**: billionaires, index, 其他数据, 指数, bloomberg, hist

---

#### ak.qdii_e_index_jsl

- **描述**: 集思录-T+0 QDII-欧美市场-欧美指数
- **数据源**: https://www.jisilu.cn/data/qdii/#qdiia
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `代码` (object): 
- `名称` (object): 
- `现价` (float64): 
- `涨幅` (object): 
- `成交` (float64): 注意单位: 万元
- `场内份额` (int64): 注意单位: 万份
- `场内新增` (int64): 注意单位: 万份
- `T-2净值` (float64): 
- `净值日期` (object): 
- `T-1估值` (float64): 
- `估值日期` (object): 
- `T-1溢价率` (object): 
- `相关标的` (object): 
- `T-1指数涨幅` (object): 
- `申购费` (object): 
- `赎回费` (object): 
- `托管费` (float64): 
- `基金公司` (object): 

**示例代码**:
```python
import akshare as ak

qdii_e_index_jsl_df = ak.qdii_e_index_jsl()
print(qdii_e_index_jsl_df)
```

**标签**: jsl, index, 其他数据, 指数, qdii

---

#### ak.qdii_e_comm_jsl

- **描述**: 集思录-T+0 QDII-欧美市场-欧美商品
- **数据源**: https://www.jisilu.cn/data/qdii/#qdiia
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `代码` (object): 
- `名称` (object): 
- `现价` (float64): 
- `涨幅` (object): 
- `成交` (float64): 注意单位: 万元
- `场内份额` (int64): 注意单位: 万份
- `场内新增` (int64): 注意单位: 万份
- `T-2净值` (float64): 
- `净值日期` (object): 
- `T-1估值` (float64): 
- `估值日期` (object): 
- `T-1溢价率` (object): 
- `相关标的` (object): 
- `T-1指数涨幅` (object): 
- `申购费` (object): 
- `赎回费` (object): 
- `托管费` (float64): 
- `基金公司` (object): 

**示例代码**:
```python
import akshare as ak

qdii_e_comm_jsl_df = ak.qdii_e_comm_jsl()
print(qdii_e_comm_jsl_df)
```

**标签**: comm, qdii, 其他数据, jsl

---

#### ak.qdii_a_index_jsl

- **描述**: 集思录-T+0 QDII-亚洲市场-亚洲指数
- **数据源**: https://www.jisilu.cn/data/qdii/#qdiia
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `代码` (object): 
- `名称` (object): 
- `现价` (float64): 
- `涨幅` (object): 
- `成交` (float64): 注意单位: 万元
- `场内份额` (int64): 注意单位: 万份
- `场内新增` (int64): 注意单位: 万份
- `净值` (float64): 
- `净值日期` (object): 
- `估值` (float64): 
- `溢价率` (object): 
- `相关标的` (object): 
- `指数涨幅` (object): 
- `申购费` (object): 
- `赎回费` (object): 
- `托管费` (float64): 
- `基金公司` (object): 

**示例代码**:
```python
import akshare as ak

qdii_a_index_jsl_df = ak.qdii_a_index_jsl()
print(qdii_a_index_jsl_df)
```

**标签**: jsl, index, 其他数据, 指数, qdii

---

#### ak.spot_price_qh

- **描述**: 99 期货-数据-期现-现货走势
- **数据源**: https://www.99qh.com/data/spotTrend
- **使用限制**: 单次返回指定 symbol 的所有历史数据；由于数据源限制，只能获取个别品种

**输入参数**:
- `symbol` (str)*: symbol="螺纹钢"; 可以通过 ak.spot_price_table_qh() 获取品种表

**输出字段**:
- `日期` (object): -
- `期货收盘价` (float64): -
- `现货价格` (float64): -

**示例代码**:
```python
import akshare as ak

spot_price_qh_df = ak.spot_price_qh(symbol='螺纹钢')
print(spot_price_qh_df)
```

**标签**: 其他数据, price, spot, qh, 期货

---

#### ak.spot_hist_sge

- **描述**: 上海黄金交易所-数据资讯-行情走势-历史数据
- **数据源**: https://www.sge.com.cn/sjzx/mrhq
- **使用限制**: 单次返回指定 symbol 的所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="Au99.99"; 可以通过 ak.spot_symbol_table_sge() 获取品种表

**输出字段**:
- `date` (object): -
- `open` (float64): -
- `close` (float64): -
- `low` (float64): -
- `high` (float64): -

**示例代码**:
```python
import akshare as ak

spot_hist_sge_df = ak.spot_hist_sge(symbol='Au99.99')
print(spot_hist_sge_df)
```

**标签**: spot, 其他数据, 历史, hist, 行情, sge

---

#### ak.spot_quotations_sge

- **描述**: 上海黄金交易所-数据资讯-行情走势-实时数据
- **数据源**: https://www.sge.com.cn/
- **使用限制**: 单次返回指定 symbol 的所有行情数据

**输入参数**:
- `symbol` (str)*: symbol="Au99.99"; 可以通过 ak.spot_symbol_table_sge() 获取品种表

**输出字段**:
- `品种` (object): -
- `时间` (object): -
- `现价` (float64): -
- `更新时间` (object): -

**示例代码**:
```python
import akshare as ak

spot_quotations_sge_df = ak.spot_quotations_sge(symbol="Au99.99")
print(spot_quotations_sge_df)
```

**标签**: 其他数据, sge, quotations, spot, 行情, 实时

---

#### ak.spot_golden_benchmark_sge

- **描述**: 上海黄金交易所-数据资讯-上海金基准价-历史数据
- **数据源**: https://www.sge.com.cn/sjzx/jzj
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `交易时间` (object): -
- `晚盘价` (float64): -
- `早盘价` (float64): -

**示例代码**:
```python
import akshare as ak

spot_golden_benchmark_sge_df = ak.spot_golden_benchmark_sge()
print(spot_golden_benchmark_sge_df)
```

**标签**: 其他数据, golden, benchmark, 历史, spot, sge

---

#### ak.spot_silver_benchmark_sge

- **描述**: 上海黄金交易所-数据资讯-上海银基准价-历史数据
- **数据源**: https://www.sge.com.cn/sjzx/shyjzj
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `交易时间` (object): -
- `晚盘价` (float64): -
- `早盘价` (float64): -

**示例代码**:
```python
import akshare as ak

spot_silver_benchmark_sge_df = ak.spot_silver_benchmark_sge()
print(spot_silver_benchmark_sge_df)
```

**标签**: 其他数据, benchmark, 历史, silver, spot, sge

---

#### ak.spot_hog_soozhu

- **描述**: 搜猪-生猪大数据-各省均价实时排行榜
- **数据源**: https://www.soozhu.com/price/data/center/
- **使用限制**: 单次返回所有实时数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `省份` (object): -
- `价格` (float64): -
- `涨跌幅` (float64): -

**示例代码**:
```python
import akshare as ak

spot_hog_soozhu_df = ak.spot_hog_soozhu()
print(spot_hog_soozhu_df)
```

**标签**: 其他数据, hog, soozhu, spot, 实时

---

#### ak.spot_hog_year_trend_soozhu

- **描述**: 搜猪-生猪大数据-今年以来全国出栏均价走势
- **数据源**: https://www.soozhu.com/price/data/center/
- **使用限制**: 单次返回近一年所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `价格` (float64): -

**示例代码**:
```python
import akshare as ak

spot_hog_year_trend_soozhu_df = ak.spot_hog_year_trend_soozhu()
print(spot_hog_year_trend_soozhu_df)
```

**标签**: trend, year, 其他数据, soozhu, spot, hog

---

#### ak.spot_hog_lean_price_soozhu

- **描述**: 搜猪-生猪大数据-全国瘦肉型肉猪
- **数据源**: https://www.soozhu.com/price/data/center/
- **使用限制**: 单次返回近半个月的历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `价格` (float64): -

**示例代码**:
```python
import akshare as ak

spot_hog_lean_price_soozhu_df = ak.spot_hog_lean_price_soozhu()
print(spot_hog_lean_price_soozhu_df)
```

**标签**: lean, 其他数据, soozhu, price, spot, hog

---

#### ak.spot_hog_three_way_soozhu

- **描述**: 搜猪-生猪大数据-全国三元仔猪
- **数据源**: https://www.soozhu.com/price/data/center/
- **使用限制**: 单次返回近半个月的历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `价格` (float64): -

**示例代码**:
```python
import akshare as ak

spot_hog_three_way_soozhu_df = ak.spot_hog_three_way_soozhu()
print(spot_hog_three_way_soozhu_df)
```

**标签**: spot, 其他数据, soozhu, way, three, hog

---

#### ak.spot_hog_crossbred_soozhu

- **描述**: 搜猪-生猪大数据-全国后备二元母猪
- **数据源**: https://www.soozhu.com/price/data/center/
- **使用限制**: 单次返回近半个月的历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `价格` (float64): -

**示例代码**:
```python
import akshare as ak

spot_hog_crossbred_soozhu_df = ak.spot_hog_crossbred_soozhu()
print(spot_hog_crossbred_soozhu_df)
```

**标签**: crossbred, 其他数据, soozhu, spot, hog

---

#### ak.spot_corn_price_soozhu

- **描述**: 搜猪-生猪大数据-全国玉米价格走势
- **数据源**: https://www.soozhu.com/price/data/center/
- **使用限制**: 单次返回近半个月的历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `价格` (float64): -

**示例代码**:
```python
import akshare as ak

spot_corn_price_soozhu_df = ak.spot_corn_price_soozhu()
print(spot_corn_price_soozhu_df)
```

**标签**: 其他数据, soozhu, corn, price, spot

---

#### ak.spot_soybean_price_soozhu

- **描述**: 搜猪-生猪大数据-全国豆粕价格走势
- **数据源**: https://www.soozhu.com/price/data/center/
- **使用限制**: 单次返回近半个月的历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `价格` (float64): -

**示例代码**:
```python
import akshare as ak

spot_soybean_price_soozhu_df = ak.spot_soybean_price_soozhu()
print(spot_soybean_price_soozhu_df)
```

**标签**: soybean, 其他数据, soozhu, price, spot

---

#### ak.spot_mixed_feed_soozhu

- **描述**: 搜猪-生猪大数据-全国育肥猪合料（含自配料）半月走势
- **数据源**: https://www.soozhu.com/price/data/center/
- **使用限制**: 单次返回近半个月的历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `价格` (float64): -

**示例代码**:
```python
import akshare as ak

spot_mixed_feed_soozhu_df = ak.spot_mixed_feed_soozhu()
print(spot_mixed_feed_soozhu_df)
```

**标签**: 其他数据, feed, soozhu, mixed, spot

---

#### ak.tool_trade_date_hist_sina

- **描述**: 新浪财经-股票交易日历数据
- **数据源**: https://finance.sina.com.cn
- **使用限制**: 单次返回从 1990-12-19 到 2024-12-31 之间的股票交易日历数据, 这里补充 1992-05-04 进入交易日

**输入参数**:
- `-` (-): -

**输出字段**:
- `trade_date` (object): 从 1990-12-19 至 2024-12-31 的股票交易日数据; 这里补充 1992-05-04 进入交易日

**示例代码**:
```python
import akshare as ak

tool_trade_date_hist_sina_df = ak.tool_trade_date_hist_sina()
print(tool_trade_date_hist_sina_df)
```

**标签**: tool, hist, 其他数据, trade, sina, 股票, date

---

### 利率数据 (14 个API)

#### ak.macro_bank_usa_interest_rate

- **描述**: 美联储利率决议报告, 数据区间从 19820927-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_interest_rate_decision
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_bank_usa_interest_rate_df = ak.macro_bank_usa_interest_rate()
print(macro_bank_usa_interest_rate_df)
```

**标签**: usa, 利率数据, bank, interest, macro, rate

---

#### ak.macro_bank_euro_interest_rate

- **描述**: 欧洲央行决议报告, 数据区间从 19990101-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_interest_rate_decision
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_bank_euro_interest_rate_df = ak.macro_bank_euro_interest_rate()
print(macro_bank_euro_interest_rate_df)
```

**标签**: 利率数据, bank, euro, interest, macro, rate

---

#### ak.macro_bank_newzealand_interest_rate

- **描述**: 新西兰联储决议报告, 数据区间从 19990401-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_newzealand_interest_rate_decision
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_bank_newzealand_interest_rate_df = ak.macro_bank_newzealand_interest_rate()
print(macro_bank_newzealand_interest_rate_df)
```

**标签**: 利率数据, newzealand, bank, interest, macro, rate

---

#### ak.macro_bank_china_interest_rate

- **描述**: 中国央行决议报告, 数据区间从 19910105-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_china_interest_rate_decision
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_bank_china_interest_rate_df = ak.macro_bank_china_interest_rate()
print(macro_bank_china_interest_rate_df)
```

**标签**: 利率数据, bank, china, interest, macro, rate

---

#### ak.macro_bank_switzerland_interest_rate

- **描述**: 瑞士央行利率决议报告, 数据区间从 20080313-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_switzerland_interest_rate_decision
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_bank_switzerland_interest_rate_df = ak.macro_bank_switzerland_interest_rate()
print(macro_bank_switzerland_interest_rate_df)
```

**标签**: 利率数据, bank, switzerland, interest, macro, rate

---

#### ak.macro_bank_english_interest_rate

- **描述**: 英国央行决议报告, 数据区间从 19700101-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_english_interest_rate_decision
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_bank_english_interest_rate_df = ak.macro_bank_english_interest_rate()
print(macro_bank_english_interest_rate_df)
```

**标签**: 利率数据, bank, interest, macro, english, rate

---

#### ak.macro_bank_australia_interest_rate

- **描述**: 澳洲联储决议报告, 数据区间从 19800201-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_australia_interest_rate_decision
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_bank_australia_interest_rate_df = ak.macro_bank_australia_interest_rate()
print(macro_bank_australia_interest_rate_df)
```

**标签**: 利率数据, bank, interest, macro, rate, australia

---

#### ak.macro_bank_japan_interest_rate

- **描述**: 日本利率决议报告, 数据区间从 20080214-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_japan_interest_rate_decision
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_bank_japan_interest_rate_df = ak.macro_bank_japan_interest_rate()
print(macro_bank_japan_interest_rate_df)
```

**标签**: 利率数据, japan, bank, interest, macro, rate

---

#### ak.macro_bank_russia_interest_rate

- **描述**: 俄罗斯利率决议报告, 数据区间从 20030601-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_russia_interest_rate_decision
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_bank_russia_interest_rate_df = ak.macro_bank_russia_interest_rate()
print(macro_bank_russia_interest_rate_df)
```

**标签**: 利率数据, bank, interest, russia, macro, rate

---

#### ak.macro_bank_india_interest_rate

- **描述**: 印度利率决议报告, 数据区间从 20000801-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_india_interest_rate_decision
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_bank_india_interest_rate_df = ak.macro_bank_india_interest_rate()
print(macro_bank_india_interest_rate_df)
```

**标签**: 利率数据, india, bank, interest, macro, rate

---

#### ak.macro_bank_brazil_interest_rate

- **描述**: 巴西利率决议报告, 数据区间从20080201-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_brazil_interest_rate_decision
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_bank_brazil_interest_rate_df = ak.macro_bank_brazil_interest_rate()
print(macro_bank_brazil_interest_rate_df)
```

**标签**: brazil, 利率数据, bank, interest, macro, rate

---

#### ak.rate_interbank

- **描述**: 东方财富-拆借利率一览-具体市场的具体品种的具体指标的拆借利率数据
- **数据源**: https://data.eastmoney.com/shibor/shibor.aspx?m=sg&t=88&d=99333&cu=sgd&type=009065&p=79
- **使用限制**: 返回所有历史数据

**输入参数**:
- `market` (str)*: market="上海银行同业拆借市场"; 参见 **市场-品种-指标一览表**
- `symbol` (str)*: symbol="Shibor人民币"; 参见 **市场-品种-指标一览表**
- `indicator` (str)*: indicator="隔夜"; 参见 **市场-品种-指标一览表**

**输出字段**:
- `日期` (object): -
- `利率` (float64): 注意单位: %
- `涨跌` (float64): 注意单位: BP

**示例代码**:
```python
import akshare as ak

rate_interbank_df = ak.rate_interbank(market="上海银行同业拆借市场", symbol="Shibor人民币", indicator="3月")
print(rate_interbank_df)
```

**标签**: rate, interbank, 利率数据

---

#### ak.repo_rate_hist

- **描述**: 回购定盘利率数据
- **数据源**: https://www.chinamoney.com.cn/chinese/bkfrr/
- **使用限制**: 单次返回指定日期间(一年)的所有历史数据

**输入参数**:
- `start_date` (str)*: start_date="20200930"; 开始时间与结束时间需要在一年内
- `end_date` (str)*: end_date="20201029"; 开始时间与结束时间需要在一年内

**输出字段**:
- `date` (object): -
- `FR001` (float64): 注意单位: %
- `FR007` (float64): 注意单位: %
- `FR014` (float64): 注意单位: %
- `FDR001` (float64): 注意单位: %
- `FDR007` (float64): 注意单位: %
- `FDR014` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

repo_rate_hist_df = ak.repo_rate_hist(start_date="20231001", end_date="20240101")
print(repo_rate_hist_df)
```

**标签**: rate, hist, repo, 利率数据

---

#### ak.repo_rate_query

- **描述**: 回购定盘利率数据
- **数据源**: https://www.chinamoney.com.cn/chinese/bkfrr/
- **使用限制**: 单次返回指定 symbol 的近期数据

**输入参数**:
- `symbol` (str)*: symbol="回购定盘利率"; choice of {"回购定盘利率", "银银间回购定盘利率"}

**输出字段**:
- `date` (object): -
- `FR001` (float64): 注意单位: %
- `FR007` (float64): 注意单位: %
- `FR014` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

repo_rate_query_df = ak.repo_rate_query(symbol="回购定盘利率")
print(repo_rate_query_df)
```

**标签**: rate, query, repo, 利率数据

---

### 基金数据 (81 个API)

#### ak.amac_member_info

- **描述**: 中国证券投资基金业协会-信息公示-会员信息-会员机构综合查询
- **数据源**: https://gs.amac.org.cn/amac-infodisc/res/pof/member/index.html
- **使用限制**: 单次返回当前时刻所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `机构（会员）名称` (object): -
- `会员代表` (object): -
- `会员类型` (object): -
- `会员编号` (object): -
- `入会时间` (object): -
- `机构类型` (object): -
- `是否星标` (object): -

**示例代码**:
```python
import akshare as ak

amac_member_info_df = ak.amac_member_info()
print(amac_member_info_df)
```

**标签**: 基金, 基金数据, member, info, amac

---

#### ak.amac_person_fund_org_list

- **描述**: 中国证券投资基金业协会-信息公示-从业人员信息-基金从业人员资格注册信息
- **数据源**: https://gs.amac.org.cn/amac-infodisc/res/pof/person/personOrgList.html
- **使用限制**: 单次返回当前时刻所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="公募基金管理公司"; choice of {"公募基金管理公司", "公募基金管理公司资管子公司", "商业银行", "证券公司", "证券公司子公司", "私募基金管理人", "保险公司子公司", "保险公司", "外包服务机构", "期货公司", "期货公司资管子公司", "媒体机构", "证券投资咨询机构", "评价机构", "外资私募证券基金管理人", "支付结算", "独立服务机构", "地方自律组织", "境外机构", "律师事务所", "会计师事务所", "交易所", "独立第三方销售机构", "证券公司资管子公司", "证券公司私募基金子公司", "其他"}

**输出字段**:
- `序号` (int64): -
- `机构名称` (object): -
- `员工人数` (object): -
- `基金从业资格` (int64): -
- `基金销售业务资格` (int64): -
- `基金经理` (int64): -
- `投资经理` (int64): -

**示例代码**:
```python
import akshare as ak

amac_person_fund_org_list_df = ak.amac_person_fund_org_list(symbol="公募基金管理公司")
print(amac_person_fund_org_list_df)
```

**标签**: 基金, 基金数据, org, person, list, fund, amac

---

#### ak.amac_person_bond_org_list

- **描述**: 中国证券投资基金业协会-信息公示-从业人员信息-债券投资交易相关人员公示
- **数据源**: https://gs.amac.org.cn/amac-infodisc/res/pof/person/personOrgList.html
- **使用限制**: 单次返回当前时刻所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `机构类型` (object): -
- `机构名称` (object): -
- `公示网址` (object): -

**示例代码**:
```python
import akshare as ak

amac_person_bond_org_list_df = ak.amac_person_bond_org_list()
print(amac_person_bond_org_list_df)
```

**标签**: 基金, 基金数据, org, bond, person, list, 债券, amac

---

#### ak.amac_manager_info

- **描述**: 中国证券投资基金业协会-信息公示-私募基金管理人公示-私募基金管理人综合查询
- **数据源**: https://gs.amac.org.cn/amac-infodisc/res/pof/manager/index.html
- **使用限制**: 单次返回当前时刻所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `私募基金管理人名称` (object): -
- `法定代表人/执行事务合伙人(委派代表)姓名` (object): -
- `机构类型` (object): -
- `注册地` (object): -
- `登记编号` (object): -
- `成立时间` (object): -
- `登记时间` (object): -

**示例代码**:
```python
import akshare as ak

amac_manager_info_df = ak.amac_manager_info()
print(amac_manager_info_df)
```

**标签**: 基金, manager, 基金数据, info, amac

---

#### ak.amac_manager_classify_info

- **描述**: 中国证券投资基金业协会-信息公示-私募基金管理人公示-私募基金管理人分类公示
- **数据源**: https://gs.amac.org.cn/amac-infodisc/res/pof/manager/managerList.html
- **使用限制**: 单次返回当前时刻所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `私募基金管理人名称` (object): -
- `法定代表人/执行事务合伙人(委派代表)姓名` (object): -
- `机构类型` (object): -
- `登记编号` (object): -
- `注册地` (object): -
- `办公地` (object): -
- `成立时间` (object): -
- `登记时间` (object): -
- `在管基金数量` (int64): -
- `会员类型` (object): -
- `是否有提示信息` (object): -
- `是否有诚信信息` (object): -

**示例代码**:
```python
import akshare as ak

amac_manager_classify_info_df = ak.amac_manager_classify_info()
print(amac_manager_classify_info_df)
```

**标签**: 基金, manager, 基金数据, info, classify, amac

---

#### ak.amac_member_sub_info

- **描述**: 中国证券投资基金业协会-信息公示-私募基金管理人公示-证券公司私募基金子公司管理人信息公示
- **数据源**: https://gs.amac.org.cn/amac-infodisc/res/pof/member/index.html?primaryInvestType=private
- **使用限制**: 单次返回当前时刻所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `机构（会员）名称` (object): -
- `会员代表` (object): -
- `会员类型` (object): -
- `会员编号` (object): -
- `入会时间` (object): -
- `公司类型` (object): -

**示例代码**:
```python
import akshare as ak

amac_member_sub_info_df = ak.amac_member_sub_info()
print(amac_member_sub_info_df)
```

**标签**: 基金, 基金数据, sub, member, info, amac

---

#### ak.amac_fund_info

- **描述**: 中国证券投资基金业协会-信息公示-基金产品公示-私募基金管理人基金产品
- **数据源**: https://gs.amac.org.cn/amac-infodisc/res/pof/fund/index.html
- **使用限制**: 单次返回指定页码之间的所有历史数据, 其中与每页 100 条的目标网站对应; 默认返回所有数据

**输入参数**:
- `start_page` (str)*: start_page='1'; 开始页码
- `end_page` (str)*: end_page="2000"; 结束页码

**输出字段**:
- `基金名称` (object): -
- `私募基金管理人名称` (object): -
- `私募基金管理人类型` (object): -
- `运行状态` (object): -
- `备案时间` (object): -
- `建立时间` (object): -
- `托管人名称` (object): -

**示例代码**:
```python
import akshare as ak

amac_fund_info_df = ak.amac_fund_info(start_page="1", end_page='100')
print(amac_fund_info_df)
```

**标签**: 基金, 基金数据, info, fund, amac

---

#### ak.amac_securities_info

- **描述**: 中国证券投资基金业协会-信息公示-基金产品公示-证券公司集合资管产品公示
- **数据源**: https://gs.amac.org.cn/amac-infodisc/res/pof/securities/index.html
- **使用限制**: 单次返回当前时刻所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `产品名称` (object): -
- `产品编码` (object): -
- `管理人名称` (object): -
- `成立日期` (object): -
- `到期时间` (object): -
- `投资类型` (object): -
- `是否分级` (object): -
- `托管人名称` (object): -
- `备案日期` (object): -
- `运作状态` (object): -

**示例代码**:
```python
import akshare as ak

amac_securities_info_df = ak.amac_securities_info()
print(amac_securities_info_df)
```

**标签**: 基金, 基金数据, info, securities, amac

---

#### ak.amac_aoin_info

- **描述**: 中国证券投资基金业协会-信息公示-基金产品公示-证券公司直投基金
- **数据源**: https://gs.amac.org.cn/amac-infodisc/res/aoin/product/index.html
- **使用限制**: 单次返回当前时刻所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `产品编码` (object): -
- `产品名称` (object): -
- `直投子公司` (object): -
- `管理机构` (object): -
- `设立日期` (object): -

**示例代码**:
```python
import akshare as ak

amac_aoin_info_df = ak.amac_aoin_info()
print(amac_aoin_info_df)
```

**标签**: 基金, 基金数据, aoin, info, amac

---

#### ak.amac_fund_sub_info

- **描述**: 中国证券投资基金业协会-信息公示-基金产品公示-证券公司私募投资基金
- **数据源**: https://gs.amac.org.cn/amac-infodisc/res/pof/subfund/index.html
- **使用限制**: 单次返回当前时刻所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `产品编码` (object): -
- `产品名称` (object): -
- `私募基金管理人名称` (object): -
- `托管人名称` (object): -
- `成立日期` (object): -
- `备案日期` (object): -

**示例代码**:
```python
import akshare as ak

amac_fund_sub_info_df = ak.amac_fund_sub_info()
print(amac_fund_sub_info_df)
```

**标签**: 基金, 基金数据, sub, info, fund, amac

---

#### ak.amac_fund_account_info

- **描述**: 中国证券投资基金业协会-信息公示-基金产品公示-基金公司及子公司集合资管产品公示
- **数据源**: https://gs.amac.org.cn/amac-infodisc/res/fund/account/index.html
- **使用限制**: 单次返回当前时刻所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `成立日期` (object): -
- `产品编码` (object): -
- `产品名称` (object): -
- `管理人名称` (object): -

**示例代码**:
```python
import akshare as ak

amac_fund_account_info_df = ak.amac_fund_account_info()
print(amac_fund_account_info_df)
```

**标签**: 基金, 基金数据, account, info, fund, amac

---

#### ak.amac_fund_abs

- **描述**: 中国证券投资基金业协会-信息公示-产品公示-资产支持专项计划
- **数据源**: https://gs.amac.org.cn/amac-infodisc/res/fund/abs/index.html
- **使用限制**: 单次返回当前时刻所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `编号` (int64): -
- `备案编号` (object): -
- `专项计划全称` (object): -
- `管理人` (object): -
- `托管人` (object): -
- `成立日期` (object): -
- `预期到期时间` (object): -
- `备案通过时间` (object): -

**示例代码**:
```python
import akshare as ak

amac_fund_abs_df = ak.amac_fund_abs()
print(amac_fund_abs_df)
```

**标签**: 基金, abs, 基金数据, fund, amac

---

#### ak.amac_futures_info

- **描述**: 中国证券投资基金业协会-信息公示-基金产品公示-期货公司集合资管产品公示
- **数据源**: https://gs.amac.org.cn/amac-infodisc/res/pof/futures/index.html
- **使用限制**: 单次返回当前时刻所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `产品名称` (object): -
- `产品编码` (object): -
- `管理人名称` (object): -
- `托管人名称` (object): -
- `成立日期` (object): -
- `投资类型` (object): -
- `是否分级` (object): -
- `备案日期` (object): -
- `到期日` (object): -
- `运作状态` (object): -

**示例代码**:
```python
import akshare as ak

amac_futures_info_df = ak.amac_futures_info()
print(amac_futures_info_df)
```

**标签**: 基金, 基金数据, 期货, info, futures, amac

---

#### ak.amac_manager_cancelled_info

- **描述**: 中国证券投资基金业协会-信息公示-诚信信息-已注销私募基金管理人名单
- **数据源**: https://gs.amac.org.cn/amac-infodisc/res/cancelled/manager/index.html
- **使用限制**: 单次返回当前时刻所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `管理人名称` (object): -
- `统一社会信用代码` (object): -
- `登记时间` (object): -
- `注销时间` (object): -
- `注销类型` (object): -

**示例代码**:
```python
import akshare as ak

amac_manager_cancelled_info_df = ak.amac_manager_cancelled_info()
print(amac_manager_cancelled_info_df)
```

**标签**: 基金, manager, 基金数据, info, cancelled, amac

---

#### ak.fund_name_em

- **描述**: 东方财富网-天天基金网-基金数据-所有基金的基本信息数据
- **数据源**: http://fund.eastmoney.com/fund.html
- **使用限制**: 单次返回当前时刻所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `基金代码` (object): -
- `拼音缩写` (object): -
- `基金简称` (object): -
- `基金类型` (object): -
- `拼音全称` (object): -

**示例代码**:
```python
import akshare as ak

fund_name_em_df = ak.fund_name_em()
print(fund_name_em_df)
```

**标签**: 基金, 基金数据, name, fund, em

---

#### ak.fund_individual_basic_info_xq

- **描述**: 雪球基金-基金详情
- **数据源**: https://danjuanfunds.com/funding/000001
- **使用限制**: 单次返回单只基金基本信息

**输入参数**:
- `symbol` (str)*: symbol="000001"; 基金代码
- `timeout` (float)*: timeout=None; 默认不设置超时参数

**输出字段**:
- `item` (object): -
- `value` (object): -

**示例代码**:
```python
import akshare as ak

fund_individual_basic_info_xq_df = ak.fund_individual_basic_info_xq(symbol="000001")
print(fund_individual_basic_info_xq_df)
```

**标签**: xq, 基金, 基金数据, basic, individual, info, fund

---

#### ak.fund_info_index_em

- **描述**: 东方财富网-天天基金网-基金数据-基金基本信息-指数型
- **数据源**: http://fund.eastmoney.com/trade/zs.html
- **使用限制**: 单次返回当前时刻所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="全部"; choice of {"全部", "沪深指数", "行业主题", "大盘指数", "中盘指数", "小盘指数", "股票指数", "债券指数"}
- `indicator` (str)*: indicator="全部"; choice of {"全部", "被动指数型", "增强指数型"}

**输出字段**:
- `基金代码` (object): -
- `基金名称` (object): -
- `单位净值` (float64): -
- `日期` (object): -
- `日增长率` (float64): 注意单位: %
- `近1周` (float64): 注意单位: %
- `近1月` (float64): 注意单位: %
- `近3月` (float64): 注意单位: %
- `近6月` (float64): 注意单位: %
- `近1年` (float64): 注意单位: %
- `近2年` (float64): 注意单位: %
- `近3年` (float64): 注意单位: %
- `今年来` (float64): 注意单位: %
- `成立来` (float64): 注意单位: %
- `手续费` (float64): 注意单位: %
- `起购金额` (object): -
- `跟踪标的` (object): -
- `跟踪方式` (object): -

**示例代码**:
```python
import akshare as ak

fund_info_index_em_df = ak.fund_info_index_em(symbol="沪深指数", indicator="增强指数型")
print(fund_info_index_em_df)
```

**标签**: 基金, 基金数据, index, 指数, info, fund, em

---

#### ak.fund_purchase_em

- **描述**: 东方财富网站-天天基金网-基金数据-基金申购状态
- **数据源**: http://fund.eastmoney.com/Fund_sgzt_bzdm.html#fcode,asc_1
- **使用限制**: 单次返回当前时刻所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (object): -
- `基金代码` (object): -
- `基金简称` (object): -
- `基金类型` (object): -
- `最新净值/万份收益` (float64): -
- `最新净值/万份收益-报告时间` (object): -
- `申购状态` (object): -
- `赎回状态` (object): -
- `下一开放日` (object): -
- `购买起点` (float64): -
- `日累计限定金额` (float64): -
- `手续费` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

fund_purchase_em_df = ak.fund_purchase_em()
print(fund_purchase_em_df)
```

**标签**: 基金, 基金数据, purchase, fund, em

---

#### ak.fund_etf_spot_em

- **描述**: 东方财富-ETF 实时行情
- **数据源**: https://quote.eastmoney.com/center/gridlist.html#fund_etf
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `IOPV实时估值` (float64): -
- `基金折价率` (float64): 注意单位: %
- `涨跌额` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `成交量` (float64): -
- `成交额` (float64): -
- `开盘价` (float64): -
- `最高价` (float64): -
- `最低价` (float64): -
- `昨收` (float64): -
- `换手率` (float64): -
- `量比` (float64): -
- `委比` (float64): -
- `外盘` (float64): -
- `内盘` (float64): -
- `主力净流入-净额` (float64): -
- `主力净流入-净占比` (float64): -
- `超大单净流入-净额` (float64): -
- `超大单净流入-净占比` (float64): -
- `大单净流入-净额` (float64): -
- `大单净流入-净占比` (float64): -
- `中单净流入-净额` (float64): -
- `中单净流入-净占比` (float64): -
- `小单净流入-净额` (float64): -
- `小单净流入-净占比` (float64): -
- `现手` (float64): -
- `买一` (float64): -
- `卖一` (float64): -
- `最新份额` (float64): -
- `流通市值` (int64): -
- `总市值` (int64): -
- `数据日期` (object): -
- `更新时间` (object): -

**示例代码**:
```python
import akshare as ak

fund_etf_spot_em_df = ak.fund_etf_spot_em()
print(fund_etf_spot_em_df)
```

**标签**: ETF, 行情, 基金数据, spot, etf, fund, em, 实时

---

#### ak.fund_etf_spot_ths

- **描述**: 同花顺理财-基金数据-每日净值-ETF-实时行情
- **数据源**: https://fund.10jqka.com.cn/datacenter/jz/kfs/etf/
- **使用限制**: 单次返回指定 date 的所有数据

**输入参数**:
- `date` (str)*: date=""; 默认返回当前最新的数据

**输出字段**:
- `序号` (int64): -
- `基金代码` (object): -
- `基金名称` (object): -
- `当前-单位净值` (float64): -
- `当前-累计净值` (float64): -
- `前一日-单位净值` (float64): -
- `前一日-累计净值` (float64): 
- `增长值` (float64): -
- `增长率` (float64): 注意单位: %
- `赎回状态` (object): -
- `申购状态` (object): -
- `最新-交易日` (object): -
- `最新-单位净值` (float64): -
- `最新-累计净值` (float64): -
- `基金类型` (object): -
- `查询日期` (object): -

**示例代码**:
```python
import akshare as ak

fund_etf_spot_ths_df = ak.fund_etf_spot_ths(date="20240620")
print(fund_etf_spot_ths_df)
```

**标签**: 基金, ths, ETF, 基金数据, spot, etf, fund, 行情, 实时

---

#### ak.fund_lof_spot_em

- **描述**: 东方财富-LOF 实时行情
- **数据源**: https://quote.eastmoney.com/center/gridlist.html#fund_lof
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌额` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `成交量` (float64): -
- `成交额` (float64): -
- `开盘价` (float64): -
- `最高价` (float64): -
- `最低价` (float64): -
- `昨收` (float64): -
- `换手率` (float64): -
- `流通市值` (int64): -
- `总市值` (int64): -

**示例代码**:
```python
import akshare as ak

fund_lof_spot_em_df = ak.fund_lof_spot_em()
print(fund_lof_spot_em_df)
```

**标签**: lof, 行情, 基金数据, spot, LOF, fund, em, 实时

---

#### ak.fund_etf_category_sina

- **描述**: 新浪财经-基金列表及行情数据
- **数据源**: http://vip.stock.finance.sina.com.cn/fund_center/index.html#jjhqetf
- **使用限制**: 单次返回指定 symbol 基金的所有数据

**输入参数**:
- `symbol` (str)*: symbol="LOF基金"; choice of {"封闭式基金", "ETF基金", "LOF基金"}

**输出字段**:
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌额` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `买入` (float64): -
- `卖出` (float64): -
- `昨收` (float64): -
- `今开` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `成交量` (int64): 注意单位: 股
- `成交额` (int64): 注意单位: 元

**示例代码**:
```python
import akshare as ak

fund_etf_category_sina_df = ak.fund_etf_category_sina(symbol="封闭式基金")
print(fund_etf_category_sina_df)
```

**标签**: 基金, 基金数据, sina, etf, fund, category, 行情

---

#### ak.fund_etf_hist_min_em

- **描述**: 东方财富-ETF 分时行情; 该接口只能获取近期的分时数据，注意时间周期的设置
- **数据源**: https://quote.eastmoney.com/sz159707.html
- **使用限制**: 单次返回指定 ETF、频率、复权调整和时间区间的分时数据, 其中 1 分钟数据只返回近 5 个交易日数据且不复权

**输入参数**:
- `symbol` (str)*: symbol='513500'; ETF 代码可以在 **ak.fund_etf_spot_em()** 中获取
- `start_date` (str)*: start_date="1979-09-01 09:32:00"; 日期时间; 默认返回所有数据
- `end_date` (str)*: end_date="2222-01-01 09:32:00"; 日期时间; 默认返回所有数据
- `period` (str)*: period='5'; choice of {'1', '5', '15', '30', '60'}; 其中 1 分钟数据返回近 5 个交易日数据且不复权
- `adjust` (str)*: adjust=''; choice of {'', 'qfq', 'hfq'}; '': 不复权, 'qfq': 前复权, 'hfq': 后复权, 其中 1 分钟数据返回近 5 个交易日数据且不复权

**输出字段**:
- `时间` (object): -
- `开盘` (float64): -
- `收盘` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `成交量` (float64): -
- `成交额` (float64): -
- `均价` (float64): -

**示例代码**:
```python
import akshare as ak

fund_etf_hist_min_em_df = ak.fund_etf_hist_min_em(symbol="511220", period="1", adjust="", start_date="2024-03-20 09:30:00", end_date="2024-03-20 17:40:00")
print(fund_etf_hist_min_em_df)
```

**标签**: em, ETF, 行情, 基金数据, hist, etf, fund, min

---

#### ak.fund_lof_hist_min_em

- **描述**: 东方财富-LOF 分时行情; 该接口只能获取近期的分时数据，注意时间周期的设置
- **数据源**: https://quote.eastmoney.com/sz166009.html
- **使用限制**: 单次返回指定 LOF、频率、复权调整和时间区间的分时数据, 其中 1 分钟数据只返回近 5 个交易日数据且不复权

**输入参数**:
- `symbol` (str)*: symbol='166009'; LOF 代码可以在 **ak.fund_lof_spot_em()** 中获取
- `start_date` (str)*: start_date="1979-09-01 09:32:00"; 日期时间; 默认返回所有数据
- `end_date` (str)*: end_date="2222-01-01 09:32:00"; 日期时间; 默认返回所有数据
- `period` (str)*: period='5'; choice of {'1', '5', '15', '30', '60'}; 其中 1 分钟数据返回近 5 个交易日数据且不复权
- `adjust` (str)*: adjust=''; choice of {'', 'qfq', 'hfq'}; '': 不复权, 'qfq': 前复权, 'hfq': 后复权, 其中 1 分钟数据返回近 5 个交易日数据且不复权

**输出字段**:
- `时间` (object): -
- `开盘` (float64): -
- `收盘` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `成交量` (float64): -
- `成交额` (float64): -
- `均价` (float64): -

**示例代码**:
```python
import akshare as ak

fund_lof_hist_min_em_df = ak.fund_lof_hist_min_em(symbol="166009", period="1", adjust="", start_date="2024-03-20 09:30:00", end_date="2024-03-20 14:40:00")
print(fund_lof_hist_min_em_df)
```

**标签**: lof, em, 行情, 基金数据, hist, LOF, fund, min

---

#### ak.fund_etf_hist_em

- **描述**: 东方财富-ETF 行情; 历史数据按日频率更新, 当日收盘价请在收盘后获取
- **数据源**: http://quote.eastmoney.com/sz159707.html
- **使用限制**: 单次返回指定 ETF、指定周期和指定日期间的历史行情日频率数据

**输入参数**:
- `symbol` (str)*: symbol='159707'; ETF 代码可以在 **ak.fund_etf_spot_em()** 中获取或查看东财主页
- `period` (str)*: period='daily'; choice of {'daily', 'weekly', 'monthly'}
- `start_date` (str)*: start_date='20000101'; 开始查询的日期
- `end_date` (str)*: end_date='20230104'; 结束查询的日期
- `adjust` (str)*: 默认返回不复权的数据; qfq: 返回前复权后的数据; hfq: 返回后复权后的数据

**输出字段**:
- `日期` (object): -
- `开盘` (float64): -
- `收盘` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `成交量` (int64): -
- `成交额` (float64): -
- `振幅` (float64): -
- `涨跌幅` (float64): -
- `涨跌额` (float64): -
- `换手率` (float64): -

**示例代码**:
```python
import akshare as ak

fund_etf_hist_em_df = ak.fund_etf_hist_em(symbol="513500", period="daily", start_date="20000101", end_date="20230201", adjust="")
print(fund_etf_hist_em_df)
```

**标签**: ETF, 行情, 基金数据, 历史, hist, etf, fund, em

---

#### ak.fund_lof_hist_em

- **描述**: 东方财富-LOF 行情; 历史数据按日频率更新, 当日收盘价请在收盘后获取
- **数据源**: https://quote.eastmoney.com/sz166009.html
- **使用限制**: 单次返回指定 LOF、指定周期和指定日期间的历史行情日频率数据

**输入参数**:
- `symbol` (str)*: symbol='166009'; LOF 代码可以在 **ak.fund_lof_spot_em()** 中获取
- `period` (str)*: period='daily'; choice of {'daily', 'weekly', 'monthly'}
- `start_date` (str)*: start_date='20000101'; 开始查询的日期
- `end_date` (str)*: end_date='20230104'; 结束查询的日期
- `adjust` (str)*: 默认返回不复权的数据; qfq: 返回前复权后的数据; hfq: 返回后复权后的数据

**输出字段**:
- `日期` (object): -
- `开盘` (float64): -
- `收盘` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `成交量` (int64): -
- `成交额` (float64): -
- `振幅` (float64): -
- `涨跌幅` (float64): -
- `涨跌额` (float64): -
- `换手率` (float64): -

**示例代码**:
```python
import akshare as ak

fund_lof_hist_em_df = ak.fund_lof_hist_em(symbol="166009", period="daily", start_date="20000101", end_date="20230703", adjust="")
print(fund_lof_hist_em_df)
```

**标签**: lof, 行情, 基金数据, 历史, hist, LOF, fund, em

---

#### ak.fund_etf_hist_sina

- **描述**: 新浪财经-基金行情的日频率行情数据
- **数据源**: http://vip.stock.finance.sina.com.cn/fund_center/index.html#jjhqetf
- **使用限制**: 单次返回指定基金的所有数据

**输入参数**:
- `symbol` (str)*: symbol="sh510050"; 基金列表可以通过 **ak.fund_etf_category_sina(symbol="LOF基金")** 可选参数为: 封闭式基金, ETF基金, LOF基金 查询

**输出字段**:
- `date` (object): -
- `open` (float64): -
- `high` (float64): -
- `low` (float64): -
- `close` (float64): -
- `volume` (int64): 注意单位: 手

**示例代码**:
```python
import akshare as ak

fund_etf_hist_sina_df = ak.fund_etf_hist_sina(symbol="sh510050")
print(fund_etf_hist_sina_df)
```

**标签**: 基金, 基金数据, hist, sina, etf, fund, 行情

---

#### ak.fund_open_fund_daily_em

- **描述**: 东方财富网-天天基金网-基金数据, 此接口在每个交易日 **16:00-23:00** 更新当日的最新开放式基金净值数据
- **数据源**: http://fund.eastmoney.com/fund.html#os_0;isall_0;ft_;pt_1
- **使用限制**: 单次返回当前时刻所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `基金代码` (str): -
- `基金简称` (str): -
- `单位净值` (float): 随时间变动
- `累计净值` (float): 随时间变动
- `前交易日-单位净值` (float): 随时间变动
- `前交易日-累计净值` (float): 随时间变动
- `日增长值` (float): -
- `日增长率` (float): -
- `申购状态` (str): -
- `赎回状态` (str): -
- `手续费` (str): 注意单位: %

**示例代码**:
```python
import akshare as ak

fund_open_fund_daily_em_df = ak.fund_open_fund_daily_em()
print(fund_open_fund_daily_em_df)
```

**标签**: 基金, 基金数据, daily, open, fund, em

---

#### ak.fund_open_fund_info_em

- **描述**: 东方财富网-天天基金网-基金数据-具体基金信息
- **数据源**: http://fund.eastmoney.com/pingzhongdata/710001.js
- **使用限制**: 单次返回当前时刻所有历史数据, 在查询基金数据的时候注意基金前后端问题

**输入参数**:
- `symbol` (str)*: symbol="710001"; 需要基金代码, 可以通过调用 **ak.fund_open_fund_daily_em()** 获取
- `indicator` (str)*: indicator="单位净值走势";  参见 **fund_open_fund_info_em** 参数一览表
- `period` (str)*: period="成立来"; 该参数只对 `累计收益率走势` 有效, choice of {"1月", "3月", "6月", "1年", "3年", "5年", "今年来", "成立来"}

**输出字段**:
- `净值日期` (object): -
- `单位净值` (float64): -
- `日增长率` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

fund_open_fund_info_em_df = ak.fund_open_fund_info_em(symbol="710001", indicator="单位净值走势")
print(fund_open_fund_info_em_df)
```

**标签**: 基金, 基金数据, info, open, fund, em

---

#### ak.fund_money_fund_daily_em

- **描述**: 东方财富网-天天基金网-基金数据-货币型基金收益, 此接口数据每个交易日 **16:00～23:00**
- **数据源**: http://fund.eastmoney.com/HBJJ_pjsyl.html
- **使用限制**: 单次返回当前时刻所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `基金代码` (str): -
- `基金简称` (str): -
- `当前交易日-万份收益` (float): -
- `当前交易日-7日年化%` (float): -
- `当前交易日-单位净值` (float): -
- `前一交易日-万份收益` (float): -
- `前一交易日-7日年化%` (float): -
- `前一交易日-单位净值` (float): -
- `日涨幅` (str): -
- `成立日期` (str): -
- `基金经理` (str): -
- `手续费` (str): -
- `可购全部` (str): -

**示例代码**:
```python
import akshare as ak

fund_money_fund_daily_em_df = ak.fund_money_fund_daily_em()
print(fund_money_fund_daily_em_df)
```

**标签**: 基金, money, 基金数据, daily, fund, em

---

#### ak.fund_money_fund_info_em

- **描述**: 东方财富网-天天基金网-基金数据-货币型基金-历史净值
- **数据源**: https://fundf10.eastmoney.com/jjjz_000009.html
- **使用限制**: 单次返回当前时刻所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="000009"; 需要基金代码, 可以通过调用 **ak.fund_money_fund_daily_em()** 获取

**输出字段**:
- `净值日期` (object): -
- `每万份收益` (float64): -
- `7日年化收益率` (float64): -
- `申购状态` (object): -
- `赎回状态` (object): -

**示例代码**:
```python
import akshare as ak

fund_money_fund_info_em_df = ak.fund_money_fund_info_em(symbol="000009")
print(fund_money_fund_info_em_df)
```

**标签**: 基金, money, 基金数据, info, 历史, fund, em

---

#### ak.fund_financial_fund_daily_em

- **描述**: 东方财富网-天天基金网-基金数据-理财型基金-实时数据, 此接口数据每个交易日 **16:00～23:00** 更新
- **数据源**: http://fund.eastmoney.com/lcjj.html#1_1__0__ljjz,desc_1_os1
- **使用限制**: 该接口由于目标网站未更新数据，暂时不能返回数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int): -
- `基金代码` (str): -
- `基金简称` (str): -
- `上一期年化收益率` (float): -
- `当前交易日-万份收益` (float): -
- `当前交易日-7日年华` (float): -
- `前一个交易日-万份收益` (float): -
- `前一个交易日-7日年华` (float): -
- `封闭期` (float): -
- `申购状态` (str): -

**示例代码**:
```python
import akshare as ak

fund_financial_fund_daily_em_df = ak.fund_financial_fund_daily_em()
print(fund_financial_fund_daily_em_df)
```

**标签**: 基金, financial, 基金数据, daily, fund, em, 实时

---

#### ak.fund_financial_fund_info_em

- **描述**: 东方财富网站-天天基金网-基金数据-理财型基金收益-历史净值明细
- **数据源**: http://fundf10.eastmoney.com/jjjz_000791.html
- **使用限制**: 单次返回当前时刻所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="000134"; 基金代码, 可以通过调用 **ak.fund_financial_fund_daily_em()** 获取

**输出字段**:
- `净值日期` (object): -
- `单位净值` (float64): -
- `累计净值` (float64): -
- `日增长率` (float64): -
- `申购状态` (object): -
- `赎回状态` (object): -
- `分红送配` (object): 注意单位: %

**示例代码**:
```python
import akshare as ak

fund_financial_fund_info_em_df = ak.fund_financial_fund_info_em(symbol="000134")
print(fund_financial_fund_info_em_df)
```

**标签**: 基金, financial, 基金数据, info, 历史, fund, em

---

#### ak.fund_graded_fund_daily_em

- **描述**: 东方财富网-天天基金网-基金数据-分级基金-实时数据, 此接口数据每个交易日 **16:00～23:00**
- **数据源**: http://fund.eastmoney.com/fjjj.html#1_1__0__zdf,desc_1
- **使用限制**: 单次返回当前时刻所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `基金代码` (str): -
- `基金简称` (str): -
- `单位净值` (float): -
- `累计净值` (float): -
- `前交易日-单位净值` (float): -
- `前交易日-累计净值` (float): -
- `日增长值` (float): -
- `日增长率` (float): 注意单位: %
- `市价` (str): -
- `折价率` (str): -
- `手续费` (str): -

**示例代码**:
```python
import akshare as ak

fund_graded_fund_daily_em_df = ak.fund_graded_fund_daily_em()
print(fund_graded_fund_daily_em_df)
```

**标签**: 基金, 基金数据, graded, daily, fund, em, 实时

---

#### ak.fund_graded_fund_info_em

- **描述**: 东方财富网站-天天基金网-基金数据-分级基金-历史数据
- **数据源**: http://fundf10.eastmoney.com/jjjz_004186.html
- **使用限制**: 单次返回当前时刻所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="150232"; 需要基金代码, 可以通过调用 **ak.fund_graded_fund_daily_em()** 获取

**输出字段**:
- `净值日期` (str): -
- `单位净值` (float): -
- `累计净值` (float): -
- `日增长率` (float): 注意单位: %; 日增长率为空原因如下: 1. 非交易日净值不参与日增长率计算(灰色数据行). 2. 上一交易日净值未披露, 日增长率无法计算.
- `申购状态` (str): -
- `赎回状态` (str): -

**示例代码**:
```python
import akshare as ak

fund_graded_fund_info_em_df = ak.fund_graded_fund_info_em(symbol="150232")
print(fund_graded_fund_info_em_df)
```

**标签**: 基金, 基金数据, graded, info, 历史, fund, em

---

#### ak.fund_etf_fund_daily_em

- **描述**: 东方财富网站-天天基金网-基金数据-场内交易基金-实时数据, 此接口数据每个交易日 **16:00～23:00**
- **数据源**: http://fund.eastmoney.com/cnjy_dwjz.html
- **使用限制**: 单次返回当前时刻所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `基金代码` (object): -
- `基金简称` (object): -
- `类型` (float64): -
- `当前交易日-单位净值` (float64): 会返回具体的日期值作为字段
- `当前交易日-累计净值` (float64): 会返回具体的日期值作为字段
- `前一个交易日-单位净值` (float64): 会返回具体的日期值作为字段
- `前一个交易日-累计净值` (float64): 会返回具体的日期值作为字段
- `增长值` (float64): -
- `增长率` (object): -
- `市价` (object): -
- `折价率` (object): -

**示例代码**:
```python
import akshare as ak

fund_etf_fund_daily_em_df = ak.fund_etf_fund_daily_em()
print(fund_etf_fund_daily_em_df)
```

**标签**: 基金, 基金数据, daily, etf, fund, em, 实时

---

#### ak.fund_etf_fund_info_em

- **描述**: 东方财富网站-天天基金网-基金数据-场内交易基金-历史净值数据
- **数据源**: http://fundf10.eastmoney.com/jjjz_004186.html
- **使用限制**: 单次返回当前时刻所有历史数据

**输入参数**:
- `fund` (str)*: fund="511280"; 基金代码, 可以通过调用 **ak.fund_etf_fund_daily_em()** 获取
- `start_date` (str)*: start_date="20000101"; 开始时间
- `end_date` (str)*: end_date="20500101"; 结束时间

**输出字段**:
- `净值日期` (object): -
- `单位净值` (float64): -
- `累计净值` (float64): -
- `日增长率` (float64): 注意单位: %
- `申购状态` (object): -
- `赎回状态` (object): -

**示例代码**:
```python
import akshare as ak

fund_etf_fund_info_em_df = ak.fund_etf_fund_info_em(fund="511280", start_date="20000101", end_date="20500101")
print(fund_etf_fund_info_em_df)
```

**标签**: 基金, 基金数据, info, 历史, etf, fund, em

---

#### ak.fund_hk_fund_hist_em

- **描述**: 东方财富网站-天天基金网-基金数据-香港基金-历史净值明细
- **数据源**: http://overseas.1234567.com.cn/f10/FundJz/968092#FHPS
- **使用限制**: 单次返回指定 code 和 symbol 所有历史数据

**输入参数**:
- `code` (str)*: code="1002200683"; 香港基金代码, 可以通过调用 **ak.fund_em_hk_rank()** 获取
- `symbol` (str)*: symbol="历史净值明细"; choice of {"历史净值明细", "分红送配详情"}

**输出字段**:
- `净值日期` (object): -
- `单位净值` (float64): -
- `日增长值` (float64): -
- `日增长率` (float64): 注意单位: %
- `单位` (object): -

**示例代码**:
```python
import akshare as ak

fund_hk_fund_hist_em_df = ak.fund_hk_fund_hist_em(code='1002200683', symbol="历史净值明细")
print(fund_hk_fund_hist_em_df)
```

**标签**: 基金, 基金数据, hk, 历史, hist, fund, em

---

#### ak.fund_etf_dividend_sina

- **描述**: 新浪财经-基金-ETF 基金-累计分红
- **数据源**: https://finance.sina.com.cn/fund/quotes/510050/bc.shtml
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="sh510050"

**输出字段**:
- `日期` (object): 除权除息日
- `累计分红` (float64): -

**示例代码**:
```python
import akshare as ak

fund_etf_dividend_sina_df = fund_etf_dividend_sina(symbol="sh510050")
print(fund_etf_dividend_sina_df)
```

**标签**: 基金, ETF, 基金数据, sina, etf, dividend, fund

---

#### ak.fund_fh_em

- **描述**: 天天基金网-基金数据-分红送配-基金分红
- **数据源**: http://fund.eastmoney.com/data/fundfenhong.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `基金代码` (object): -
- `基金简称` (object): -
- `权益登记日` (object): -
- `除息日期` (object): -
- `分红` (float64): 注意单位: 元/份
- `分红发放日` (object): -

**示例代码**:
```python
import akshare as ak

fund_fh_em_df = ak.fund_fh_em()
print(fund_fh_em_df)
```

**标签**: 基金, fh, 基金数据, fund, em

---

#### ak.fund_cf_em

- **描述**: 天天基金网-基金数据-分红送配-基金拆分
- **数据源**: http://fund.eastmoney.com/data/fundchaifen.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `基金代码` (object): -
- `基金简称` (object): -
- `拆分折算日` (object): -
- `拆分类型` (object): -
- `拆分折算` (float64): 注意单位: 每份

**示例代码**:
```python
import akshare as ak

fund_cf_em_df = ak.fund_cf_em()
print(fund_cf_em_df)
```

**标签**: 基金, cf, 基金数据, fund, em

---

#### ak.fund_fh_rank_em

- **描述**: 天天基金网-基金数据-分红送配-基金分红排行
- **数据源**: http://fund.eastmoney.com/data/fundleijifenhong.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `基金代码` (object): -
- `基金简称` (object): -
- `累计分红` (float64): 注意单位: 元/份
- `累计次数` (int64): -
- `成立日期` (object): -

**示例代码**:
```python
import akshare as ak

fund_fh_rank_em_df = ak.fund_fh_rank_em()
print(fund_fh_rank_em_df)
```

**标签**: 基金, fh, 基金数据, rank, fund, em

---

#### ak.fund_open_fund_rank_em

- **描述**: 东方财富网-数据中心-开放式基金排行
- **数据源**: https://fund.eastmoney.com/data/fundranking.html
- **使用限制**: 单次返回当前时刻所有数据

**输入参数**:
- `symbol` (str)*: symbol="全部"; choice of {"全部", "股票型", "混合型", "债券型", "指数型", "QDII", "FOF"}

**输出字段**:
- `序号` (int64): -
- `基金代码` (object): -
- `基金简称` (object): -
- `日期` (object): -
- `单位净值` (float64): -
- `累计净值` (float64): -
- `日增长率` (float64): 注意单位: %
- `近1周` (float64): 注意单位: %
- `近1月` (float64): 注意单位: %
- `近3月` (float64): 注意单位: %
- `近6月` (float64): 注意单位: %
- `近1年` (float64): 注意单位: %
- `近2年` (float64): 注意单位: %
- `近3年` (float64): 注意单位: %
- `今年来` (float64): 注意单位: %
- `成立来` (float64): 注意单位: %
- `自定义` (float64): 注意单位: %
- `手续费` (object): -

**示例代码**:
```python
import akshare as ak

fund_open_fund_rank_em_df = ak.fund_open_fund_rank_em(symbol="全部")
print(fund_open_fund_rank_em_df)
```

**标签**: 基金, 基金数据, rank, open, fund, em

---

#### ak.fund_exchange_rank_em

- **描述**: 东方财富网-数据中心-场内交易基金排行榜
- **数据源**: https://fund.eastmoney.com/data/fbsfundranking.html
- **使用限制**: 单次返回当前时刻所有数据, 每个交易日 17 点后更新

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `基金代码` (object): -
- `基金简称` (object): -
- `类型` (object): -
- `日期` (object): -
- `单位净值` (float64): -
- `累计净值` (float64): -
- `近1周` (float64): 注意单位: %
- `近1月` (float64): 注意单位: %
- `近3月` (float64): 注意单位: %
- `近6月` (float64): 注意单位: %
- `近1年` (float64): 注意单位: %
- `近2年` (float64): 注意单位: %
- `近3年` (float64): 注意单位: %
- `今年来` (float64): 注意单位: %
- `成立来` (float64): 注意单位: %
- `成立日期` (object): -

**示例代码**:
```python
import akshare as ak

fund_exchange_rank_em_df = ak.fund_exchange_rank_em()
print(fund_exchange_rank_em_df)
```

**标签**: 基金, 基金数据, exchange, rank, fund, em

---

#### ak.fund_money_rank_em

- **描述**: 东方财富网-数据中心-货币型基金排行
- **数据源**: https://fund.eastmoney.com/data/hbxfundranking.html
- **使用限制**: 单次返回当前时刻所有数据, 每个交易日 17 点后更新, 货币基金的单位净值均为 1.0000 元，最新一年期定存利率: 1.50%

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `基金代码` (object): -
- `基金简称` (object): -
- `日期` (object): -
- `万份收益` (float64): 注意单位: %
- `年化收益率7日` (float64): 注意单位: %
- `年化收益率14日` (float64): 注意单位: %
- `年化收益率28日` (float64): 注意单位: %
- `近1月` (float64): 注意单位: %
- `近3月` (float64): 注意单位: %
- `近6月` (float64): 注意单位: %
- `近1年` (float64): 注意单位: %
- `近2年` (float64): 注意单位: %
- `近3年` (float64): 注意单位: %
- `近5年` (float64): 注意单位: %
- `今年来` (float64): 注意单位: %
- `成立来` (float64): 注意单位: %
- `手续费` (object): -

**示例代码**:
```python
import akshare as ak

fund_money_rank_em_df = ak.fund_money_rank_em()
print(fund_money_rank_em_df)
```

**标签**: 基金, money, 基金数据, rank, fund, em

---

#### ak.fund_lcx_rank_em

- **描述**: 东方财富网-数据中心-理财基金排行, 每个交易日17点后更新, 货币基金的单位净值均为 1.0000 元，最新一年期定存利率: 1.50%
- **数据源**: https://fund.eastmoney.com/data/lcxfundranking.html#t;c0;r;sSYL_Z;ddesc;pn50;f;os1;
- **使用限制**: 由于目标网站没有数据，该接口暂时未能返回数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `基金代码` (object): -
- `基金简称` (object): -
- `日期` (object): -
- `万份收益` (float64): -
- `年化收益率7日` (float64): 注意单位: %
- `年化收益率14日` (float64): 注意单位: %
- `年化收益率28日` (float64): 注意单位: %
- `近1周` (float64): 注意单位: %
- `近1月` (float64): 注意单位: %
- `近3月` (float64): 注意单位: %
- `近6月` (float64): 注意单位: %
- `今年来` (float64): 注意单位: %
- `成立来` (float64): 注意单位: %
- `可购买` (float64): 可购买
- `手续费` (object): -

**示例代码**:
```python
import akshare as ak

fund_lcx_rank_em_df = ak.fund_lcx_rank_em()
print(fund_lcx_rank_em_df)
```

**标签**: 基金, 基金数据, lcx, rank, fund, em

---

#### ak.fund_hk_rank_em

- **描述**: 东方财富网-数据中心-基金排行-香港基金排行
- **数据源**: https://overseas.1234567.com.cn/FundList
- **使用限制**: 单次返回当前时刻所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `基金代码` (object): -
- `基金简称` (object): -
- `币种` (object): -
- `日期` (object): -
- `单位净值` (float64): -
- `日增长率` (float64): 注意单位: %
- `近1周` (float64): 注意单位: %
- `近1月` (float64): 注意单位: %
- `近3月` (float64): 注意单位: %
- `近6月` (float64): 注意单位: %
- `近1年` (float64): 注意单位: %
- `近2年` (float64): 注意单位: %
- `近3年` (float64): 注意单位: %
- `今年来` (float64): 注意单位: %
- `成立来` (float64): 注意单位: %
- `可购买` (object): -
- `香港基金代码` (object): 用于查询历史净值数据, 通过该字段查询相关的数据

**示例代码**:
```python
import akshare as ak

fund_hk_rank_em_df = ak.fund_hk_rank_em()
print(fund_hk_rank_em_df)
```

**标签**: 基金, 基金数据, rank, hk, fund, em

---

#### ak.fund_individual_achievement_xq

- **描述**: 雪球基金-基金详情-基金业绩-详情
- **数据源**: https://danjuanfunds.com/rn/funding/:code/RankInfo?symbol=000001&fd_type=2&btn_pos=1
- **使用限制**: 单次返回单只基金业绩详情

**输入参数**:
- `symbol` (str)*: symbol="000001"; 基金代码
- `timeout` (float)*: timeout=None; 默认不设置超时参数

**输出字段**:
- `业绩类型` (object): -
- `周期` (object): -
- `本产品区间收益` (float64): 注意单位: %
- `本产品最大回撒` (float64): 注意单位: %
- `周期收益同类排名` (object): -

**示例代码**:
```python
import akshare as ak

fund_individual_achievement_xq_df = ak.fund_individual_achievement_xq(symbol="000001")
print(fund_individual_achievement_xq_df)
```

**标签**: xq, 基金, 基金数据, individual, achievement, fund

---

#### ak.fund_value_estimation_em

- **描述**: 东方财富网-数据中心-净值估算
- **数据源**: http://fund.eastmoney.com/fundguzhi.html
- **使用限制**: 单次返回当前交易日指定 symbol 的所有数据

**输入参数**:
- `symbol` (str)*: symbol='全部'; 默认返回所有数据; choice of {'全部', '股票型', '混合型', '债券型', '指数型', 'QDII', 'ETF联接', 'LOF', '场内交易基金'}

**输出字段**:
- `序号` (str): -
- `基金代码` (str): -
- `基金名称` (str): -
- `交易日-估算数据-估算值` (float): -
- `交易日-估算数据-估算增长率` (str): -
- `交易日-公布数据-单位净值` (float): -
- `交易日-公布数据-日增长率` (str): -
- `估算偏差` (str): -
- `交易日-单位净值` (str): -

**示例代码**:
```python
import akshare as ak

fund_value_estimation_em_df = ak.fund_value_estimation_em(symbol="混合型")
print(fund_value_estimation_em_df)
```

**标签**: 基金数据, estimation, value, fund, em

---

#### ak.fund_individual_analysis_xq

- **描述**: 雪球基金-基金详情-数据分析
- **数据源**: https://danjuanfunds.com/funding/000001
- **使用限制**: 返回单只基金历史表现分析数据

**输入参数**:
- `symbol` (str)*: symbol="000001"; 基金代码
- `timeout` (float)*: timeout=None; 默认不设置超时参数

**输出字段**:
- `周期` (object): -
- `较同类风险收益比` (int64): 注意单位：%
- `较同类抗风险波动` (int64): 注意单位：%
- `年化波动率` (float64): 注意单位：%
- `年化夏普比率` (float64): -
- `最大回撤` (float64): 注意单位：%

**示例代码**:
```python
import akshare as ak

fund_individual_analysis_xq_df = ak.fund_individual_analysis_xq(symbol="000001")
print(fund_individual_analysis_xq_df)
```

**标签**: xq, 基金, 基金数据, individual, analysis, fund

---

#### ak.fund_individual_profit_probability_xq

- **描述**: 雪球基金-基金详情-盈利概率；历史任意时点买入，持有满X时间，盈利概率，以及平均收益
- **数据源**: https://danjuanfunds.com/funding/000001
- **使用限制**: 单次返回单只基金历史任意时点买入，持有满 X 时间，盈利概率，以及平均收益

**输入参数**:
- `symbol` (str)*: symbol="000001"; 基金代码
- `timeout` (float)*: timeout=None; 默认不设置超时参数

**输出字段**:
- `持有时长` (object): -
- `盈利概率` (object): 注意单位：%
- `平均收益` (object): 注意单位：%

**示例代码**:
```python
import akshare as ak

fund_individual_profit_probability_xq_df = ak.fund_individual_profit_probability_xq(symbol="000001")
print(fund_individual_profit_probability_xq_df)
```

**标签**: xq, 基金, probability, 基金数据, profit, individual, 历史, fund

---

#### ak.fund_individual_detail_hold_xq

- **描述**: 雪球基金-基金详情-基金持仓-详情
- **数据源**: https://danjuanfunds.com/rn/fund-detail/archive?id=103&code=000001
- **使用限制**: 单次返回单只基金指定日期的持仓大类资产比例

**输入参数**:
- `symbol` (str)*: symbol="000001"; 基金代码
- `date` (str)*: date="20231231"; 季度日期
- `timeout` (float)*: timeout=None; 默认不设置超时参数

**输出字段**:
- `资产类型` (object): -
- `仓位占比` (float64): 注意单位：%

**示例代码**:
```python
import akshare as ak

fund_individual_detail_hold_xq_df = ak.fund_individual_detail_hold_xq(symbol="002804", date="20231231")
print(fund_individual_detail_hold_xq_df)
```

**标签**: xq, 基金, 基金数据, hold, individual, fund, detail

---

#### ak.fund_fee_em

- **描述**: 天天基金-基金档案-购买信息
- **数据源**: https://fundf10.eastmoney.com/jjfl_015641.html
- **使用限制**: 单次返回指定 symbol 的 indicator 数据

**输入参数**:
- `symbol` (str)*: symbol="015641"; 基金代码
- `indicator` (str)*: indicator="申购费率"; choice of {"交易状态", "申购与赎回金额", "交易确认日", "运作费用", "认购费率", "申购费率", "赎回费率"}

**输出字段**:
- `费用类型` (object): -
- `条件或名称` (object): -
- `费用` (float64): -

**示例代码**:
```python
import akshare as ak

fund_fee_em_df = fund_fee_em(symbol="015641", indicator="认购费率")
print(fund_fee_em_df)
```

**标签**: 基金, 基金数据, fee, fund, em

---

#### ak.fund_individual_detail_info_xq

- **描述**: 雪球基金-基金详情-基金交易规则
- **数据源**: https://danjuanfunds.com/djapi/fund/detail/675091
- **使用限制**: 单次返回单只基金基金交易规则

**输入参数**:
- `symbol` (str)*: symbol="000001"; 基金代码
- `timeout` (float)*: timeout=None; 默认不设置超时参数

**输出字段**:
- `费用类型` (object): -
- `条件或名称` (object): -
- `费用` (float64): -

**示例代码**:
```python
import akshare as ak

fund_individual_detail_info_xq_df = ak.fund_individual_detail_info_xq(symbol="000001")
print(fund_individual_detail_info_xq_df)
```

**标签**: xq, 基金, 基金数据, individual, info, fund, detail

---

#### ak.fund_portfolio_hold_em

- **描述**: 天天基金网-基金档案-投资组合-基金持仓
- **数据源**: https://fundf10.eastmoney.com/ccmx_000001.html
- **使用限制**: 单次返回指定 symbol 和 date 的所有持仓数据

**输入参数**:
- `symbol` (str)*: symbol="000001"; 基金代码, 可以通过调用 **ak.fund_name_em()** 接口获取
- `date` (str)*: date="2024"; 指定年份

**输出字段**:
- `序号` (int64): -
- `股票代码` (object): -
- `股票名称` (object): -
- `占净值比例` (float64): 注意单位: %
- `持股数` (float64): 注意单位: 万股
- `持仓市值` (float64): 注意单位: 万元
- `季度` (object): -

**示例代码**:
```python
import akshare as ak

fund_portfolio_hold_em_df = ak.fund_portfolio_hold_em(symbol="000001", date="2024")
print(fund_portfolio_hold_em_df)
```

**标签**: 基金, 基金数据, hold, portfolio, fund, em

---

#### ak.fund_portfolio_bond_hold_em

- **描述**: 天天基金网-基金档案-投资组合-债券持仓
- **数据源**: https://fundf10.eastmoney.com/ccmx_000001.html
- **使用限制**: 单次返回指定 symbol 和 date 的所有持仓数据

**输入参数**:
- `symbol` (str)*: symbol="000001"; 基金代码, 可以通过调用 **ak.fund_name_em()** 接口获取
- `date` (str)*: date="2023"; 指定年份

**输出字段**:
- `序号` (int64): -
- `债券代码` (object): -
- `债券名称` (object): -
- `占净值比例` (float64): 注意单位: %
- `持仓市值` (float64): 注意单位: 万元
- `季度` (object): -

**示例代码**:
```python
import akshare as ak

fund_portfolio_bond_hold_em_df = ak.fund_portfolio_bond_hold_em(symbol="000001", date="2023")
print(fund_portfolio_bond_hold_em_df)
```

**标签**: 基金, 基金数据, hold, bond, portfolio, 债券, fund, em

---

#### ak.fund_portfolio_industry_allocation_em

- **描述**: 天天基金网-基金档案-投资组合-行业配置
- **数据源**: https://fundf10.eastmoney.com/hytz_000001.html
- **使用限制**: 单次返回指定 symbol 和 date 的所有持仓数据

**输入参数**:
- `symbol` (str)*: symbol="000001"; 基金代码, 可以通过调用 **ak.fund_name_em()** 接口获取
- `date` (str)*: date="2023"; 指定年份

**输出字段**:
- `序号` (int64): -
- `行业类别` (object): -
- `占净值比例` (float64): 注意单位: %
- `市值` (float64): 注意单位: 万元
- `截止时间` (object): -

**示例代码**:
```python
import akshare as ak

fund_portfolio_industry_allocation_em_df = ak.fund_portfolio_industry_allocation_em(symbol="000001", date="2023")
print(fund_portfolio_industry_allocation_em_df)
```

**标签**: allocation, 基金, industry, 基金数据, portfolio, fund, em

---

#### ak.fund_portfolio_change_em

- **描述**: 天天基金网-基金档案-投资组合-重大变动
- **数据源**: https://fundf10.eastmoney.com/ccbd_000001.html
- **使用限制**: 单次返回指定 symbol、indicator 和 date 的所有重大变动数据

**输入参数**:
- `symbol` (str)*: symbol="003567"; 基金代码, 可以通过调用 **ak.fund_name_em()** 接口获取
- `indicator` (str)*: indicator="累计买入"; choice of {"累计买入", "累计卖出"}
- `date` (str)*: date="2023"; 指定年份

**输出字段**:
- `序号` (int64): -
- `股票代码` (object): -
- `股票名称` (object): -
- `本期累计买入金额` (float64): 注意单位: 万元
- `占期初基金资产净值比例` (float64): 注意单位: %
- `季度` (object): -

**示例代码**:
```python
import akshare as ak

fund_portfolio_change_em_df = ak.fund_portfolio_change_em(symbol="003567", indicator="累计买入", date="2023")
print(fund_portfolio_change_em_df)
```

**标签**: 基金, 基金数据, change, portfolio, fund, em

---

#### ak.fund_rating_all

- **描述**: 天天基金网-基金评级-基金评级总汇
- **数据源**: https://fund.eastmoney.com/data/fundrating.html
- **使用限制**: 单次返回所有基金评级数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `代码` (object): -
- `简称` (object): -
- `基金经理` (object): -
- `基金公司` (object): -
- `5星评级家数` (int64): -
- `上海证券` (float64): -
- `招商证券` (float64): -
- `济安金信` (float64): -
- `手续费` (float64): -
- `类型` (object): -

**示例代码**:
```python
import akshare as ak

fund_rating_all_df = ak.fund_rating_all()
print(fund_rating_all_df)
```

**标签**: 基金, 基金数据, rating, all, fund

---

#### ak.fund_rating_sh

- **描述**: 天天基金网-基金评级-上海证券评级
- **数据源**: https://fund.eastmoney.com/data/fundrating_3.html
- **使用限制**: 单次返回指定交易日的所有基金评级数据

**输入参数**:
- `date` (str)*: date='20230630'; https://fund.eastmoney.com/data/fundrating_3.html 获取查询日期

**输出字段**:
- `代码` (object): -
- `简称` (object): -
- `基金经理` (object): -
- `基金公司` (object): -
- `3年期评级-3年评级` (int64): -
- `3年期评级-较上期` (float64): -
- `5年期评级-5年评级` (float64): -
- `5年期评级-较上期` (float64): -
- `单位净值` (float64): -
- `日期` (object): -
- `日增长率` (float64): 注意单位: %
- `近1年涨幅` (float64): 注意单位: %
- `近3年涨幅` (float64): 注意单位: %
- `近5年涨幅` (float64): 注意单位: %
- `手续费` (object): -
- `类型` (object): -

**示例代码**:
```python
import akshare as ak

fund_rating_sh_df = ak.fund_rating_sh(date='20230630')
print(fund_rating_sh_df)
```

**标签**: 基金, 基金数据, rating, sh, fund

---

#### ak.fund_rating_zs

- **描述**: 天天基金网-基金评级-招商证券评级
- **数据源**: http://fund.eastmoney.com/data/fundrating_2.html
- **使用限制**: 单次返回指定交易日的所有基金评级数据

**输入参数**:
- `date` (str)*: date='20230331'; https://fund.eastmoney.com/data/fundrating_2.html 获取查询日期

**输出字段**:
- `代码` (object): -
- `简称` (object): -
- `基金经理` (object): -
- `基金公司` (object): -
- `3年期评级-3年评级` (int64): -
- `3年期评级-较上期` (float64): -
- `单位净值` (float64): -
- `日期` (object): -
- `日增长率` (float64): 注意单位: %
- `近1年涨幅` (float64): 注意单位: %
- `近3年涨幅` (float64): 注意单位: %
- `近5年涨幅` (float64): 注意单位: %
- `手续费` (object): -

**示例代码**:
```python
import akshare as ak

fund_rating_zs_df = ak.fund_rating_zs(date='20230331')
print(fund_rating_zs_df)
```

**标签**: 基金, 基金数据, zs, rating, fund

---

#### ak.fund_rating_ja

- **描述**: 天天基金网-基金评级-济安金信评级
- **数据源**: https://fund.eastmoney.com/data/fundrating_4.html
- **使用限制**: 单次返回指定交易日的所有基金评级数据

**输入参数**:
- `date` (str)*: date='20200930'; https://fund.eastmoney.com/data/fundrating_4.html 获取查询日期

**输出字段**:
- `代码` (object): -
- `简称` (object): -
- `基金经理` (object): -
- `基金公司` (object): -
- `3年期评级-3年评级` (int64): -
- `3年期评级-较上期` (float64): -
- `单位净值` (float64): -
- `日期` (object): -
- `日增长率` (float64): 注意单位: %
- `近1年涨幅` (float64): 注意单位: %
- `近3年涨幅` (float64): 注意单位: %
- `近5年涨幅` (float64): 注意单位: %
- `手续费` (object): -
- `类型` (object): -

**示例代码**:
```python
import akshare as ak

fund_rating_ja_df = ak.fund_rating_ja(date='20200930')
print(fund_rating_ja_df)
```

**标签**: 基金, 基金数据, ja, rating, fund

---

#### ak.fund_manager_em

- **描述**: 天天基金网-基金数据-基金经理大全
- **数据源**: https://fund.eastmoney.com/manager/default.html
- **使用限制**: 单次返回所有基金经理数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `姓名` (object): -
- `所属公司` (object): -
- `现任基金` (object): -
- `累计从业时间` (int64): 注意单位: 天
- `现任基金资产总规模` (float64): 注意单位: 亿元
- `现任基金最佳回报` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

fund_manager_em_df = ak.fund_manager_em()
print(fund_manager_em_df)
```

**标签**: 基金, manager, 基金数据, fund, em

---

#### ak.fund_new_found_em

- **描述**: 天天基金网-基金数据-新发基金-新成立基金
- **数据源**: https://fund.eastmoney.com/data/xinfound.html
- **使用限制**: 单次返回所有新发基金数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `基金代码` (object): -
- `基金简称` (object): -
- `发行公司` (object): -
- `基金类型` (object): -
- `集中认购期` (object): -
- `募集份额` (float64): 注意单位: 亿份
- `成立日期` (object): -
- `成立来涨幅` (float64): 注意单位: %
- `基金经理` (object): -
- `申购状态` (object): -
- `优惠费率` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

fund_new_found_em_df = ak.fund_new_found_em()
print(fund_new_found_em_df)
```

**标签**: 基金, 基金数据, new, fund, found, em

---

#### ak.fund_scale_open_sina

- **描述**: 基金数据中心-基金规模-开放式基金
- **数据源**: https://vip.stock.finance.sina.com.cn/fund_center/index.html#jjhqetf
- **使用限制**: 单次返回指定 symbol 的基金规模数据

**输入参数**:
- `symbol` (str)*: symbol="股票型基金"; choice of {"股票型基金", "混合型基金", "债券型基金", "货币型基金", "QDII基金"}

**输出字段**:
- `序号` (int64): -
- `基金代码` (object): -
- `基金简称` (object): -
- `单位净值` (float64): 注意单位: 元
- `总募集规模` (float64): 注意单位: 万份
- `最近总份额` (float64): 注意单位: 份
- `成立日期` (object): -
- `基金经理` (object): -
- `更新日期` (object): -

**示例代码**:
```python
import akshare as ak

fund_scale_open_sina_df = ak.fund_scale_open_sina(symbol='股票型基金')
print(fund_scale_open_sina_df)
```

**标签**: 基金, sina, 基金数据, open, scale, fund

---

#### ak.fund_scale_close_sina

- **描述**: 基金数据中心-基金规模-封闭式基金
- **数据源**: https://vip.stock.finance.sina.com.cn/fund_center/index.html#jjhqetf
- **使用限制**: 单次返回所有封闭式基金的基金规模数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `基金代码` (object): -
- `基金简称` (object): -
- `单位净值` (float64): 注意单位: 元
- `总募集规模` (float64): 注意单位: 万份
- `最近总份额` (float64): 注意单位: 份
- `成立日期` (object): -
- `基金经理` (object): -
- `更新日期` (object): -

**示例代码**:
```python
import akshare as ak

fund_scale_close_sina_df = ak.fund_scale_close_sina()
print(fund_scale_close_sina_df)
```

**标签**: 基金, close, sina, 基金数据, scale, fund

---

#### ak.fund_scale_structured_sina

- **描述**: 基金数据中心-基金规模-分级子基金
- **数据源**: https://vip.stock.finance.sina.com.cn/fund_center/index.html#jjgmfjall
- **使用限制**: 单次返回所有分级子基金的基金规模数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `基金代码` (object): -
- `基金简称` (object): -
- `单位净值` (float64): 注意单位: 元
- `总募集规模` (float64): 注意单位: 万份
- `最近总份额` (float64): 注意单位: 份
- `成立日期` (object): -
- `基金经理` (object): -
- `更新日期` (object): -

**示例代码**:
```python
import akshare as ak

fund_scale_structured_sina_df = ak.fund_scale_structured_sina()
print(fund_scale_structured_sina_df)
```

**标签**: 基金, sina, 基金数据, structured, scale, fund

---

#### ak.fund_aum_em

- **描述**: 天天基金网-基金数据-基金规模
- **数据源**: https://fund.eastmoney.com/Company/lsgm.html
- **使用限制**: 单次返回所有基金规模数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `基金公司` (object): -
- `成立时间` (object): -
- `全部管理规模` (float64): 注意单位: 亿元
- `全部基金数` (int64): -
- `全部经理数` (int64): -
- `更新日期` (object): -

**示例代码**:
```python
import akshare as ak

fund_aum_em_df = ak.fund_aum_em()
print(fund_aum_em_df)
```

**标签**: 基金, aum, 基金数据, fund, em

---

#### ak.fund_aum_trend_em

- **描述**: 天天基金网-基金数据-市场全部基金规模走势
- **数据源**: http://fund.eastmoney.com/Company/default.html
- **使用限制**: 单次返回所有市场全部基金规模走势数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `date` (object): -
- `value` (float64): -

**示例代码**:
```python
import akshare as ak

fund_aum_trend_em_df = ak.fund_aum_trend_em()
print(fund_aum_trend_em_df)
```

**标签**: 基金, trend, aum, 基金数据, fund, em

---

#### ak.fund_aum_hist_em

- **描述**: 天天基金网-基金数据-基金公司历年管理规模排行列表
- **数据源**: http://fund.eastmoney.com/Company/lsgm.html
- **使用限制**: 单次返回所有基金公司历年管理规模排行列表数据

**输入参数**:
- `year` (str)*: year="2023"; 从 2001 年开始

**输出字段**:
- `序号` (int64): -
- `基金公司` (object): -
- `总规模` (float64): -
- `股票型` (float64): -
- `混合型` (float64): -
- `债券型` (float64): -
- `指数型` (float64): -
- `QDII` (float64): -
- `货币型` (float64): -

**示例代码**:
```python
import akshare as ak

fund_aum_hist_em_df = ak.fund_aum_hist_em(year="2023")
print(fund_aum_hist_em_df)
```

**标签**: 基金, aum, 基金数据, hist, fund, em

---

#### ak.reits_realtime_em

- **描述**: 东方财富网-行情中心-REITs-沪深 REITs-实时行情
- **数据源**: http://quote.eastmoney.com/center/gridlist.html#fund_reits_all
- **使用限制**: 单次返回所有 REITs 的实时行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌额` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `成交量` (int64): -
- `成交额` (float64): -
- `开盘价` (float64): -
- `最高价` (float64): -
- `最低价` (float64): -
- `昨收` (float64): -

**示例代码**:
```python
import akshare as ak

reits_realtime_em_df = ak.reits_realtime_em()
print(reits_realtime_em_df)
```

**标签**: 行情, reits, 基金数据, em, 实时, realtime

---

#### ak.reits_hist_em

- **描述**: 东方财富网-行情中心-REITs-沪深 REITs-历史行情
- **数据源**: https://quote.eastmoney.com/sh508097.html
- **使用限制**: 单次返回指定 symbol 的历史行情数据

**输入参数**:
- `symbol` (str)*: symbol="508097"; REITs 代码

**输出字段**:
- `日期` (object): -
- `今开` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `最新价` (float64): -
- `成交量` (int64): -
- `成交额` (float64): -
- `振幅` (float64): 注意单位: %
- `换手` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

reits_hist_em_df = ak.reits_hist_em(symbol="508097")
print(reits_hist_em_df)
```

**标签**: 行情, reits, 基金数据, 历史, hist, em

---

#### ak.fund_report_stock_cninfo

- **描述**: 巨潮资讯-数据中心-专题统计-基金报表-基金重仓股
- **数据源**: https://webapi.cninfo.com.cn/#/thematicStatistics
- **使用限制**: 返回指定 date 的所有数据; date 从 2017 年开始

**输入参数**:
- `date` (str)*: date="20210630"; choice of {"XXXX0331", "XXXX0630", "XXXX0930", "XXXX1231"}, 其中 XXXX 为年份

**输出字段**:
- `序号` (int64): -
- `股票代码` (object): -
- `股票简称` (object): -
- `报告期` (object): -
- `基金覆盖家数` (int64): -
- `持股总数` (object): -
- `持股总市值` (object): -

**示例代码**:
```python
import akshare as ak

fund_report_stock_cninfo_df = ak.fund_report_stock_cninfo(date="20210630")
print(fund_report_stock_cninfo_df)
```

**标签**: report, 基金, stock, 基金数据, cninfo, fund

---

#### ak.fund_report_industry_allocation_cninfo

- **描述**: 巨潮资讯-数据中心-专题统计-基金报表-基金行业配置
- **数据源**: https://webapi.cninfo.com.cn/#/thematicStatistics
- **使用限制**: 返回指定 date 的所有数据; date 从 2017 年开始

**输入参数**:
- `date` (str)*: date="20210630"; choice of {"XXXX0331", "XXXX0630", "XXXX0930", "XXXX1231"}, 其中 XXXX 为年份

**输出字段**:
- `行业编码` (object): -
- `证监会行业名称` (object): -
- `报告期` (object): -
- `基金覆盖家数` (int64): 注意单位: 只
- `行业规模` (float64): 注意单位: 亿元
- `占净资产比例` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

fund_report_industry_allocation_cninfo_df = ak.fund_report_industry_allocation_cninfo(date="20210630")
print(fund_report_industry_allocation_cninfo_df)
```

**标签**: report, allocation, 基金, industry, 基金数据, cninfo, fund

---

#### ak.fund_report_asset_allocation_cninfo

- **描述**: 巨潮资讯-数据中心-专题统计-基金报表-基金资产配置
- **数据源**: https://webapi.cninfo.com.cn/#/thematicStatistics
- **使用限制**: 返回所有基金资产配置数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `报告期` (object): -
- `基金覆盖家数` (object): 注意单位: 只
- `股票权益类占净资产比例` (object): 注意单位: %
- `债券固定收益类占净资产比例` (object): 注意单位: %
- `现金货币类占净资产比例` (object): 注意单位: %
- `基金市场净资产规模` (object): 注意单位: 亿元

**示例代码**:
```python
import akshare as ak

fund_report_asset_allocation_cninfo_df = ak.fund_report_asset_allocation_cninfo()
print(fund_report_asset_allocation_cninfo_df)
```

**标签**: report, allocation, 基金, 基金数据, cninfo, fund, asset

---

#### ak.fund_scale_change_em

- **描述**: 天天基金网-基金数据-规模份额-规模变动
- **数据源**: https://fund.eastmoney.com/data/gmbdlist.html
- **使用限制**: 返回所有规模变动数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `截止日期` (object): -
- `基金家数` (int64): -
- `期间申购` (float64): 注意单位: 亿份
- `期间赎回` (float64): 注意单位: 亿份
- `期末总份额` (float64): 注意单位: 亿份
- `期末净资产` (float64): 注意单位: 亿份

**示例代码**:
```python
import akshare as ak

fund_scale_change_em_df = ak.fund_scale_change_em()
print(fund_scale_change_em_df)
```

**标签**: 基金, 基金数据, change, scale, fund, em

---

#### ak.fund_hold_structure_em

- **描述**: 天天基金网-基金数据-规模份额-持有人结构
- **数据源**: https://fund.eastmoney.com/data/cyrjglist.html
- **使用限制**: 返回所有持有人结构数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `截止日期` (object): -
- `基金家数` (int64): -
- `机构持有比列` (float64): 注意单位: %
- `个人持有比列` (float64): 注意单位: %
- `内部持有比列` (float64): 注意单位: %
- `总份额` (float64): 注意单位: 亿份

**示例代码**:
```python
import akshare as ak

fund_hold_structure_em_df = ak.fund_hold_structure_em()
print(fund_hold_structure_em_df)
```

**标签**: 基金, 基金数据, hold, fund, structure, em

---

#### ak.fund_stock_position_lg

- **描述**: 乐咕乐股-基金仓位-股票型基金仓位
- **数据源**: https://legulegu.com/stockdata/fund-position/pos-stock
- **使用限制**: 返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `date` (object): -
- `close` (float64): 注意单位: 沪深 300 收盘价
- `position` (float64): 注意单位: 持仓比例

**示例代码**:
```python
import akshare as ak

fund_stock_position_lg_df = ak.fund_stock_position_lg()
print(fund_stock_position_lg_df)
```

**标签**: 基金, lg, position, stock, 基金数据, fund, 股票

---

#### ak.fund_balance_position_lg

- **描述**: 乐咕乐股-基金仓位-平衡混合型基金仓位
- **数据源**: https://legulegu.com/stockdata/fund-position/pos-pingheng
- **使用限制**: 返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `date` (object): -
- `close` (float64): 注意单位: 沪深 300 收盘价
- `position` (float64): 注意单位: 持仓比例

**示例代码**:
```python
import akshare as ak

fund_balance_position_lg_df = ak.fund_balance_position_lg()
print(fund_balance_position_lg_df)
```

**标签**: 基金, lg, position, balance, 基金数据, fund

---

#### ak.fund_linghuo_position_lg

- **描述**: 乐咕乐股-基金仓位-灵活配置型基金仓位
- **数据源**: https://legulegu.com/stockdata/fund-position/pos-linghuo
- **使用限制**: 返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `date` (object): -
- `close` (float64): 注意单位: 沪深 300 收盘价
- `position` (float64): 注意单位: 持仓比例

**示例代码**:
```python
import akshare as ak

fund_linghuo_position_lg_df = ak.fund_linghuo_position_lg()
print(fund_linghuo_position_lg_df)
```

**标签**: 基金, lg, position, 基金数据, fund, linghuo

---

#### ak.fund_announcement_personnel_em

- **描述**: 东方财富网站-天天基金网-基金档案-基金公告-人事调整
- **数据源**: http://fundf10.eastmoney.com/jjgg_000001_4.html
- **使用限制**: 返回所有历史数据

**输入参数**:
- `symbol` (str)*: 基金代码，可以通过调用 ak.fund_name_em() 接口获取

**输出字段**:
- `基金代码` (object): 基金代码
- `公告标题` (object): -
- `基金名称` (object): 基金名称
- `公告日期` (object): 公告的发布日期
- `报告ID` (object): 获取报告详情的依据; 拼接后可以获取公告地址

**示例代码**:
```python
import akshare as ak

fund_announcement_personnel_em_df = ak.fund_announcement_personnel_em(symbol="000001")
print(fund_announcement_personnel_em_df)
```

**标签**: 基金, personnel, 基金数据, announcement, fund, em

---

### 外汇数据 (10 个API)

#### ak.forex_spot_em

- **描述**: 东方财富网-行情中心-外汇市场-所有汇率-实时行情数据
- **数据源**: https://quote.eastmoney.com/center/gridlist.html#forex_all
- **使用限制**: 单次返回所有实时行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌额` (float64): -
- `涨跌幅` (float64): -
- `今开` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `昨收` (float64): -

**示例代码**:
```python
import akshare as ak

forex_spot_em_df = ak.forex_spot_em()
print(forex_spot_em_df)
```

**标签**: 外汇, 行情, 外汇数据, spot, forex, em, 实时

---

#### ak.forex_hist_em

- **描述**: 东方财富网-行情中心-外汇市场-所有汇率-历史行情数据
- **数据源**: https://quote.eastmoney.com/cnyrate/EURCNYC.html
- **使用限制**: 单次返回指定 symbol 的历史行情数据

**输入参数**:
- `symbol` (str)*: symbol="USDCNH"; 品种代码；可以通过 ak.forex_spot_em() 来获取所有可获取历史行情数据的品种代码

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌额` (float64): -
- `涨跌幅` (float64): -
- `今开` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `昨收` (float64): -

**示例代码**:
```python
import akshare as ak

forex_hist_em_df = ak.forex_hist_em(symbol="USDCNH")
print(forex_hist_em_df)
```

**标签**: 外汇, 行情, 外汇数据, 历史, hist, forex, em

---

#### ak.currency_boc_sina

- **描述**: 新浪财经-中行人民币牌价历史数据
- **数据源**: https://biz.finance.sina.com.cn/forex/forex.php?startdate=2012-01-01&enddate=2021-06-14&money_code=EUR&type=0
- **使用限制**: 单次返回指定日期的所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="美元"; choice of {'美元', '英镑', '欧元', '澳门元', '泰国铢', '菲律宾比索', '港币', '瑞士法郎', '新加坡元', '瑞典克朗', '丹麦克朗', '挪威克朗', '日元', '加拿大元', '澳大利亚元', '新西兰元', '韩国元'}
- `start_date` (str)*: start_date="20230304"; 开始日期和结束日期之间的间隔要超过 6 个月
- `end_date` (str)*: end_date="20231110"; 开始日期和结束日期之间的间隔要超过 6 个月

**输出字段**:
- `日期` (object): -
- `中行汇买价` (float64): 注意单位: 元
- `中行钞买价` (float64): 注意单位: 元
- `中行钞卖价/汇卖价` (float64): 注意单位: 元
- `央行中间价` (float64): 注意单位: 元

**示例代码**:
```python
import akshare as ak

currency_boc_sina_df = ak.currency_boc_sina(symbol="美元", start_date="20230304", end_date="20231110")
print(currency_boc_sina_df)
```

**标签**: boc, currency, 外汇数据, 历史, sina

---

#### ak.currency_boc_safe

- **描述**: 外汇管理局-人民币汇率中间价
- **数据源**: https://www.safe.gov.cn/safe/rmbhlzjj/index.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `美元` (float64): -
- `欧元` (float64): -
- `日元` (float64): -
- `港元` (float64): -
- `英镑` (float64): -
- `林吉特` (float64): -
- `卢布` (float64): -
- `澳元` (float64): -
- `加元` (float64): -
- `新西兰元` (float64): -
- `新加坡元` (float64): -
- `瑞士法郎` (float64): -
- `兰特` (float64): -
- `韩元` (float64): -
- `迪拉姆` (float64): -
- `里亚尔` (float64): -
- `福林` (float64): -
- `兹罗提` (float64): -
- `丹麦克朗` (float64): -
- `瑞典克朗` (float64): -
- `挪威克朗` (float64): -
- `里拉` (float64): -
- `比索` (float64): -
- `泰铢` (float64): -

**示例代码**:
```python
import akshare as ak

currency_boc_safe_df = ak.currency_boc_safe()
print(currency_boc_safe_df)
```

**标签**: 外汇, boc, currency, 外汇数据, safe

---

#### ak.fx_spot_quote

- **描述**: 人民币外汇即期报价
- **数据源**: http://www.chinamoney.com.cn/chinese/mkdatapfx/
- **使用限制**: 单次返回实时行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `货币对` (object): 
- `买报价` (float64): 
- `卖报价` (float64): 

**示例代码**:
```python
import akshare as ak

fx_spot_quote_df = ak.fx_spot_quote()
print(fx_spot_quote_df)
```

**标签**: 外汇, 外汇数据, quote, spot, fx

---

#### ak.fx_swap_quote

- **描述**: 人民币外汇远掉报价
- **数据源**: http://www.chinamoney.com.cn/chinese/mkdatapfx/
- **使用限制**: 单次返回实时行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `货币对` (object): e.g., "USD/CNY"
- `1周` (object): e.g., "11.50/12.00"
- `1月` (object): 
- `3月` (object): 
- `6月` (object): 
- `9月` (object): 
- `1年` (object): 

**示例代码**:
```python
import akshare as ak

fx_swap_quote_df = ak.fx_swap_quote()
print(fx_swap_quote_df)
```

**标签**: 外汇, 外汇数据, quote, swap, fx

---

#### ak.fx_pair_quote

- **描述**: 外币对即期报价
- **数据源**: http://www.chinamoney.com.cn/chinese/mkdatapfx/
- **使用限制**: 单次返回当前时点最近更新的即时数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `货币对` (object): e.g., "AUD/USD"
- `买报价` (float64): e.g., "0.68460"
- `卖报价` (float64): e.g., "0.68461"

**示例代码**:
```python
import akshare as ak

fx_pair_quote_df = ak.fx_pair_quote()
print(fx_pair_quote_df)
```

**标签**: 外汇数据, fx, quote, pair

---

#### ak.currency_pair_map

- **描述**: 指定币种的所有能够获取到的货币对信息，历史数据可以调用 **ak.currency_history()** 获取
- **数据源**: https://cn.investing.com/currencies/cny-jmd
- **使用限制**: 单次返回指定币种的所有能获取数据的货币对

**输入参数**:
- `symbol` (str)*: symbol="人民币"; 此处提供中文的币种名称, 可以访问[网页](https://cn.investing.com/currencies/cny-jmd) 的页面下方查看

**输出字段**:
- `name` (object): 货币对中文简称
- `code` (float64): 货币对代码

**示例代码**:
```python
import akshare as ak

currency_pair_map_df = ak.currency_pair_map(symbol="人民币")
print(currency_pair_map_df)
```

**标签**: pair, currency, 外汇数据, map, 历史

---

#### ak.macro_fx_sentiment

- **描述**: 货币对-投机情绪报告
- **数据源**: https://datacenter.jin10.com/reportType/dc_ssi_trends
- **使用限制**: 单次返回指定日期所有品种的数据(所指定的日期必须在当前交易日之前的30个交易日内)

**输入参数**:
- `start_date` (str)*: start_date="2020-04-07"; 所指定的日期必须在当前交易日之前的30个交易日内
- `end_date` (str)*: end_date="2020-04-07"; 与 start_date 一致

**输出字段**:
- `date` (object): 间隔10分钟
- `AUDJPY` (float64): -
- `AUDUSD` (float64): -
- `EURAUD` (float64): -
- `EURJPY` (float64): -
- `EURUSD` (float64): -
- `GBPJPY` (float64): -
- `GBPUSD` (float64): -
- `NZDUSD` (float64): -
- `USDCAD` (float64): -
- `USDCHF` (float64): -
- `USDJPY` (float64): -
- `USDX` (float64): -
- `XAUUSD` (float64): -

**示例代码**:
```python
import akshare as ak
from datetime import datetime

test_date = datetime.now().date().isoformat().replace("-", "")
macro_fx_sentiment_df = ak.macro_fx_sentiment(start_date=test_date, end_date=test_date)
print(macro_fx_sentiment_df)
```

**标签**: 外汇数据, fx, macro, sentiment

---

#### ak.fx_quote_baidu

- **描述**: 百度股市通-外汇-行情榜单
- **数据源**: https://gushitong.baidu.com/top/foreign-common-%E5%B8%B8%E7%94%A8
- **使用限制**: 单次返回指定 symbol 当前时点的行情报价

**输入参数**:
- `symbol` (str)*: symbol="人民币"; choice of {"人民币", 美元"}

**输出字段**:
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌额` (float64): -
- `涨跌幅` (float64): -

**示例代码**:
```python
import akshare as ak

fx_quote_baidu_df = ak.fx_quote_baidu(symbol="人民币")
print(fx_quote_baidu_df)
```

**标签**: 外汇, 外汇数据, baidu, quote, fx, 行情

---

### 宏观数据 (215 个API)

#### ak.macro_cnbs

- **描述**: 中国国家金融与发展实验室-中国宏观杠杆率数据
- **数据源**: http://114.115.232.154:8080/
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `年份` (object): 日期, 年-月
- `居民部门` (float64): -
- `非金融企业部门` (float64): -
- `政府部门` (float64): -
- `中央政府` (float64): -
- `地方政府` (float64): -
- `实体经济部门` (float64): -
- `金融部门资产方` (float64): -
- `金融部门负债方` (float64): -

**示例代码**:
```python
import akshare as ak

macro_cnbs_df = ak.macro_cnbs()
print(macro_cnbs_df)
```

**标签**: 宏观, cnbs, macro, 宏观数据

---

#### ak.macro_china_qyspjg

- **描述**: 东方财富-经济数据一览-中国-企业商品价格指数, 数据区间从 20050101-至今
- **数据源**: http://data.eastmoney.com/cjsj/qyspjg.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `月份` (object): -
- `总指数-指数值` (float64): -
- `总指数-同比增长` (float64): 注意单位: %
- `总指数-环比增长` (float64): 注意单位: %
- `农产品-指数值` (float64): -
- `农产品-同比增长` (float64): 注意单位: %
- `农产品-环比增长` (float64): 注意单位: %
- `矿产品-指数值` (float64): -
- `矿产品-同比增长` (float64): 注意单位: %
- `矿产品-环比增长` (float64): 注意单位: %
- `煤油电-指数值` (float64): -
- `煤油电-同比增长` (float64): 注意单位: %
- `煤油电-环比增长` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_qyspjg_df = ak.macro_china_qyspjg()
print(macro_china_qyspjg_df)
```

**标签**: 指数, qyspjg, 宏观数据, china, macro

---

#### ak.macro_china_fdi

- **描述**: 东方财富-经济数据一览-中国-外商直接投资数据, 数据区间从 200801-202307
- **数据源**: https://data.eastmoney.com/cjsj/fdi.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `月份` (object): -
- `当月` (int64): -
- `当月-同比增长` (float64): 注意单位: 美元
- `当月-环比增长` (float64): 注意单位: %
- `累计` (float64): 注意单位: 美元
- `累计-同比增长` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_fdi_df = ak.macro_china_fdi()
print(macro_china_fdi_df)
```

**标签**: china, fdi, macro, 宏观数据

---

#### ak.macro_china_lpr

- **描述**: 中国 LPR 品种数据, 数据区间从 19910421-至今
- **数据源**: https://data.eastmoney.com/cjsj/globalRateLPR.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `TRADE_DATE` (object): 日期
- `LPR1Y` (float64): LPR_1Y利率(%)
- `LPR5Y` (float64): LPR_5Y利率(%)
- `RATE_1` (float64): 短期贷款利率:6个月至1年(含)(%)
- `RATE_2` (float64): 中长期贷款利率:5年以上(%)

**示例代码**:
```python
import akshare as ak

macro_china_lpr_df = ak.macro_china_lpr()
print(macro_china_lpr_df)
```

**标签**: china, macro, 宏观数据, lpr

---

#### ak.macro_china_urban_unemployment

- **描述**: 国家统计局-月度数据-城镇调查失业率
- **数据源**: https://data.stats.gov.cn/easyquery.htm?cn=A01&zb=A0203&sj=202304
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `date` (object): 年月
- `item` (object): -
- `value` (float64): -

**示例代码**:
```python
import akshare as ak

macro_china_urban_unemployment_df = ak.macro_china_urban_unemployment()
print(macro_china_urban_unemployment_df)
```

**标签**: urban, 宏观数据, china, macro, unemployment

---

#### ak.macro_china_shrzgm

- **描述**: 商务数据中心-国内贸易-社会融资规模增量统计, 数据区间从 201501-至今
- **数据源**: http://data.mofcom.gov.cn/gnmy/shrzgm.shtml
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `月份` (object): 年月
- `社会融资规模增量` (float64): 注意单位: 亿元
- `其中-人民币贷款` (float64): 注意单位: 亿元
- `其中-委托贷款外币贷款` (float64): 注意单位: 折合人民币, 亿元
- `其中-委托贷款` (float64): 注意单位: 亿元
- `其中-信托贷款` (float64): 注意单位: 亿元
- `其中-未贴现银行承兑汇票` (float64): 注意单位: 亿元
- `其中-企业债券` (float64): 注意单位: 亿元
- `其中-非金融企业境内股票融资` (float64): 注意单位: 亿元

**示例代码**:
```python
import akshare as ak

macro_china_shrzgm_df = ak.macro_china_shrzgm()
print(macro_china_shrzgm_df)
```

**标签**: china, shrzgm, macro, 宏观数据

---

#### ak.macro_china_gdp_yearly

- **描述**: 金十数据中心-中国 GDP 年率报告, 数据区间从 20110120-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_chinese_gdp_yoy
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_gdp_yearly_df = ak.macro_china_gdp_yearly()
print(macro_china_gdp_yearly_df)
```

**标签**: gdp, 宏观数据, china, macro, yearly

---

#### ak.macro_china_cpi_yearly

- **描述**: 中国年度 CPI 数据, 数据区间从 19860201-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_chinese_cpi_yoy
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_cpi_yearly_df = ak.macro_china_cpi_yearly()
print(macro_china_cpi_yearly_df)
```

**标签**: 宏观数据, china, cpi, macro, yearly

---

#### ak.macro_china_cpi_monthly

- **描述**: 中国月度 CPI 数据, 数据区间从 19960201-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_chinese_cpi_mom
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_cpi_monthly_df = ak.macro_china_cpi_monthly()
print(macro_china_cpi_monthly_df)
```

**标签**: monthly, 宏观数据, china, cpi, macro

---

#### ak.macro_china_ppi_yearly

- **描述**: 中国年度 PPI 数据, 数据区间从 19950801-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_chinese_ppi_yoy
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_ppi_yearly_df = ak.macro_china_ppi_yearly()
print(macro_china_ppi_yearly_df)
```

**标签**: 宏观数据, ppi, china, macro, yearly

---

#### ak.macro_china_exports_yoy

- **描述**: 中国以美元计算出口年率报告, 数据区间从 19820201-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_chinese_exports_yoy
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_exports_yoy_df = ak.macro_china_exports_yoy()
print(macro_china_exports_yoy_df)
```

**标签**: exports, 宏观数据, china, macro, yoy

---

#### ak.macro_china_imports_yoy

- **描述**: 中国以美元计算进口年率报告, 数据区间从 19960201-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_chinese_imports_yoy
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_imports_yoy_df = ak.macro_china_imports_yoy()
print(macro_china_imports_yoy_df)
```

**标签**: imports, 宏观数据, china, macro, yoy

---

#### ak.macro_china_trade_balance

- **描述**: 中国以美元计算贸易帐报告, 数据区间从19810201-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_chinese_trade_balance
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: 亿美元
- `预测值` (float64): 注意单位: 亿美元
- `前值` (float64): 注意单位: 亿美元

**示例代码**:
```python
import akshare as ak

macro_china_trade_balance_df = ak.macro_china_trade_balance()
print(macro_china_trade_balance_df)
```

**标签**: balance, 宏观数据, china, macro, trade

---

#### ak.macro_china_gyzjz

- **描述**: 东方财富-中国工业增加值增长, 数据区间从 2008 - 至今
- **数据源**: https://data.eastmoney.com/cjsj/gyzjz.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `月份` (object): -
- `同比增长` (float64): 注意单位: %
- `累计增长` (float64): 注意单位: %
- `发布时间` (object): -

**示例代码**:
```python
import akshare as ak

macro_china_gyzjz_df = ak.macro_china_gyzjz()
print(macro_china_gyzjz_df)
```

**标签**: china, gyzjz, macro, 宏观数据

---

#### ak.macro_china_industrial_production_yoy

- **描述**: 中国规模以上工业增加值年率报告, 数据区间从 19900301-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_chinese_industrial_production_yoy
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_industrial_production_yoy_df = ak.macro_china_industrial_production_yoy()
print(macro_china_industrial_production_yoy_df)
```

**标签**: 宏观数据, production, china, macro, yoy, industrial

---

#### ak.macro_china_pmi_yearly

- **描述**: 中国年度PMI数据, 数据区间从 20050201-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_chinese_manufacturing_pmi
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): -
- `预测值` (float64): -
- `前值` (float64): -

**示例代码**:
```python
import akshare as ak

macro_china_pmi_yearly_df = ak.macro_china_pmi_yearly()
print(macro_china_pmi_yearly_df)
```

**标签**: pmi, 宏观数据, china, macro, yearly

---

#### ak.macro_china_cx_pmi_yearly

- **描述**: 中国年度财新 PMI 数据, 数据区间从 20120120-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_chinese_caixin_manufacturing_pmi
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): -
- `预测值` (float64): -
- `前值` (float64): -

**示例代码**:
```python
import akshare as ak

macro_china_cx_pmi_yearly_df = ak.macro_china_cx_pmi_yearly()
print(macro_china_cx_pmi_yearly_df)
```

**标签**: pmi, cx, 宏观数据, china, macro, yearly

---

#### ak.macro_china_cx_services_pmi_yearly

- **描述**: 中国财新服务业 PMI 报告, 数据区间从 20120405-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_chinese_caixin_services_pmi
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): -
- `预测值` (float64): -
- `前值` (float64): -

**示例代码**:
```python
import akshare as ak

macro_china_cx_services_pmi_yearly_df = ak.macro_china_cx_services_pmi_yearly()
print(macro_china_cx_services_pmi_yearly_df)
```

**标签**: pmi, cx, 宏观数据, china, services, macro, yearly

---

#### ak.macro_china_non_man_pmi

- **描述**: 中国官方非制造业 PMI, 数据区间从 20160101-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_chinese_non_manufacturing_pmi
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_non_man_pmi_df = ak.macro_china_non_man_pmi()
print(macro_china_non_man_pmi_df)
```

**标签**: pmi, 宏观数据, man, china, macro, non

---

#### ak.macro_china_fx_reserves_yearly

- **描述**: 中国年度外汇储备数据, 数据区间从 20140115-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_chinese_fx_reserves
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: 亿美元
- `预测值` (float64): 注意单位: 亿美元
- `前值` (float64): 注意单位: 亿美元

**示例代码**:
```python
import akshare as ak

macro_china_fx_reserves_yearly_df = ak.macro_china_fx_reserves_yearly()
print(macro_china_fx_reserves_yearly_df)
```

**标签**: 外汇, reserves, 宏观数据, china, macro, yearly, fx

---

#### ak.macro_china_m2_yearly

- **描述**: 中国年度 M2 数据, 数据区间从 19980201-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_chinese_m2_money_supply_yoy
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_m2_yearly_df = ak.macro_china_m2_yearly()
print(macro_china_m2_yearly_df)
```

**标签**: 宏观数据, m2, china, macro, yearly

---

#### ak.macro_china_new_house_price

- **描述**: 中国新房价指数月度数据, 数据区间从 201101-至今
- **数据源**: http://data.eastmoney.com/cjsj/newhouse.html
- **使用限制**: 单次返回指定城市的所有历史数据

**输入参数**:
- `city_first` (str)*: city_first="北京"; 城市列表见目标网站
- `city_second` (str)*: city_second="上海"; 城市列表见目标网站

**输出字段**:
- `日期` (object): 日期
- `城市` (object): -
- `新建商品住宅价格指数-环比` (float64): -
- `新建商品住宅价格指数-同比` (float64): -
- `新建商品住宅价格指数-定基` (float64): -
- `二手住宅价格指数-环比` (float64): -
- `二手住宅价格指数-同比` (float64): -
- `二手住宅价格指数-定基` (float64): -

**示例代码**:
```python
import akshare as ak

macro_china_new_house_price_df = ak.macro_china_new_house_price(city_first="北京", city_second="上海")
print(macro_china_new_house_price_df)
```

**标签**: house, 指数, 宏观数据, china, macro, new, price

---

#### ak.macro_china_enterprise_boom_index

- **描述**: 中国企业景气及企业家信心指数数据, 数据区间从 2005 一季度-至今
- **数据源**: http://data.eastmoney.com/cjsj/qyjqzs.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `季度` (object): 日期
- `企业景气指数-指数` (float64): -
- `企业景气指数-同比` (float64): 注意单位: %
- `企业景气指数-环比` (float64): 注意单位: %
- `企业家信心指数-指数` (float64): -
- `企业家信心指数-同比` (float64): 注意单位: %
- `企业家信心指数-环比` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_enterprise_boom_index_df = ak.macro_china_enterprise_boom_index()
print(macro_china_enterprise_boom_index_df)
```

**标签**: index, 指数, enterprise, 宏观数据, china, boom, macro

---

#### ak.macro_china_national_tax_receipts

- **描述**: 中国全国税收收入数据, 数据区间从 2005 一季度-至今
- **数据源**: http://data.eastmoney.com/cjsj/nationaltaxreceipts.aspx
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `季度` (object): 日期
- `税收收入合计` (float64): 注意单位: 亿元
- `较上年同期` (float64): 注意单位: %
- `季度环比` (float64): -

**示例代码**:
```python
import akshare as ak

macro_china_national_tax_receipts_df = ak.macro_china_national_tax_receipts()
print(macro_china_national_tax_receipts_df)
```

**标签**: receipts, national, 宏观数据, china, tax, macro

---

#### ak.macro_china_bank_financing

- **描述**: 银行理财产品发行数量, 数据区间从 2000 一月-至今
- **数据源**: https://data.eastmoney.com/cjsj/hyzs_list_EMI01516267.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `最新值` (int64): -
- `涨跌幅` (float64): 注意单位: %
- `近3月涨跌幅` (float64): 注意单位: %
- `近6月涨跌幅` (float64): 注意单位: %
- `近1年涨跌幅` (float64): 注意单位: %
- `近2年涨跌幅` (float64): 注意单位: %
- `近3年涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_bank_financing_df = ak.macro_china_bank_financing()
print(macro_china_bank_financing_df)
```

**标签**: bank, 宏观数据, china, macro, financing

---

#### ak.macro_china_insurance_income

- **描述**: 原保险保费收入, 数据区间从 200407-至今
- **数据源**: https://data.eastmoney.com/cjsj/hyzs_list_EMM00088870.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `最新值` (int64): -
- `涨跌幅` (float64): 注意单位: %
- `近3月涨跌幅` (float64): 注意单位: %
- `近6月涨跌幅` (float64): 注意单位: %
- `近1年涨跌幅` (float64): 注意单位: %
- `近2年涨跌幅` (float64): 注意单位: %
- `近3年涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_insurance_income_df = ak.macro_china_insurance_income()
print(macro_china_insurance_income_df)
```

**标签**: insurance, income, 宏观数据, china, macro

---

#### ak.macro_china_mobile_number

- **描述**: 手机出货量, 数据区间从 201201-至今
- **数据源**: https://data.eastmoney.com/cjsj/hyzs_list_EMI00225823.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `最新值` (int64): -
- `涨跌幅` (float64): 注意单位: %
- `近3月涨跌幅` (float64): 注意单位: %
- `近6月涨跌幅` (float64): 注意单位: %
- `近1年涨跌幅` (float64): 注意单位: %
- `近2年涨跌幅` (float64): 注意单位: %
- `近3年涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_mobile_number_df = ak.macro_china_mobile_number()
print(macro_china_mobile_number_df)
```

**标签**: number, mobile, 宏观数据, china, macro

---

#### ak.macro_china_vegetable_basket

- **描述**: 菜篮子产品批发价格指数, 数据区间从 20050927-至今
- **数据源**: https://data.eastmoney.com/cjsj/hyzs_list_EMI00009275.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `最新值` (int64): -
- `涨跌幅` (float64): 注意单位: %
- `近3月涨跌幅` (float64): 注意单位: %
- `近6月涨跌幅` (float64): 注意单位: %
- `近1年涨跌幅` (float64): 注意单位: %
- `近2年涨跌幅` (float64): 注意单位: %
- `近3年涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_vegetable_basket_df = ak.macro_china_vegetable_basket()
print(macro_china_vegetable_basket_df)
```

**标签**: 指数, 宏观数据, china, vegetable, macro, basket

---

#### ak.macro_china_agricultural_product

- **描述**: 农产品批发价格总指数, 数据区间从 20050927-至今
- **数据源**: https://data.eastmoney.com/cjsj/hyzs_list_EMI00009274.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `最新值` (int64): -
- `涨跌幅` (float64): 注意单位: %
- `近3月涨跌幅` (float64): 注意单位: %
- `近6月涨跌幅` (float64): 注意单位: %
- `近1年涨跌幅` (float64): 注意单位: %
- `近2年涨跌幅` (float64): 注意单位: %
- `近3年涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_agricultural_product_df = ak.macro_china_agricultural_product()
print(macro_china_agricultural_product_df)
```

**标签**: agricultural, 指数, 宏观数据, china, macro, product

---

#### ak.macro_china_agricultural_index

- **描述**: 农副指数数据, 数据区间从 20111205-至今
- **数据源**: https://data.eastmoney.com/cjsj/hyzs_list_EMI00662543.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `最新值` (int64): -
- `涨跌幅` (float64): 注意单位: %
- `近3月涨跌幅` (float64): 注意单位: %
- `近6月涨跌幅` (float64): 注意单位: %
- `近1年涨跌幅` (float64): 注意单位: %
- `近2年涨跌幅` (float64): 注意单位: %
- `近3年涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_agricultural_index_df = ak.macro_china_agricultural_index()
print(macro_china_agricultural_index_df)
```

**标签**: agricultural, index, 指数, 宏观数据, china, macro

---

#### ak.macro_china_energy_index

- **描述**: 能源指数数据, 数据区间从 20111205-至今
- **数据源**: https://data.eastmoney.com/cjsj/hyzs_list_EMI00662539.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `最新值` (int64): -
- `涨跌幅` (float64): 注意单位: %
- `近3月涨跌幅` (float64): 注意单位: %
- `近6月涨跌幅` (float64): 注意单位: %
- `近1年涨跌幅` (float64): 注意单位: %
- `近2年涨跌幅` (float64): 注意单位: %
- `近3年涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_energy_index_df = ak.macro_china_energy_index()
print(macro_china_energy_index_df)
```

**标签**: index, 指数, 宏观数据, china, energy, macro

---

#### ak.macro_china_commodity_price_index

- **描述**: 大宗商品价格数据, 数据区间从 20111205-至今
- **数据源**: https://data.eastmoney.com/cjsj/hyzs_list_EMI00662535.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `最新值` (int64): -
- `涨跌幅` (float64): 注意单位: %
- `近3月涨跌幅` (float64): 注意单位: %
- `近6月涨跌幅` (float64): 注意单位: %
- `近1年涨跌幅` (float64): 注意单位: %
- `近2年涨跌幅` (float64): 注意单位: %
- `近3年涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_commodity_price_index_df = ak.macro_china_commodity_price_index()
print(macro_china_commodity_price_index_df)
```

**标签**: index, commodity, 宏观数据, china, macro, price

---

#### ak.macro_global_sox_index

- **描述**: 费城半导体指数数据, 数据区间从 19940504-至今
- **数据源**: https://data.eastmoney.com/cjsj/hyzs_list_EMI00055562.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `最新值` (int64): -
- `涨跌幅` (float64): 注意单位: %
- `近3月涨跌幅` (float64): 注意单位: %
- `近6月涨跌幅` (float64): 注意单位: %
- `近1年涨跌幅` (float64): 注意单位: %
- `近2年涨跌幅` (float64): 注意单位: %
- `近3年涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_global_sox_index_df = ak.macro_global_sox_index()
print(macro_global_sox_index_df)
```

**标签**: index, 指数, 宏观数据, sox, macro, global

---

#### ak.macro_china_yw_electronic_index

- **描述**: 义乌小商品指数-电子元器件数据, 数据区间从 20060911-至今
- **数据源**: https://data.eastmoney.com/cjsj/hyzs_list_EMI00055551.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `最新值` (int64): -
- `涨跌幅` (float64): 注意单位: %
- `近3月涨跌幅` (float64): 注意单位: %
- `近6月涨跌幅` (float64): 注意单位: %
- `近1年涨跌幅` (float64): 注意单位: %
- `近2年涨跌幅` (float64): 注意单位: %
- `近3年涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_yw_electronic_index_df = ak.macro_china_yw_electronic_index()
print(macro_china_yw_electronic_index_df)
```

**标签**: index, 指数, 宏观数据, china, macro, yw, electronic

---

#### ak.macro_china_construction_index

- **描述**: 建材指数数据, 数据区间从 20111205-至今
- **数据源**: https://data.eastmoney.com/cjsj/hyzs_list_EMI00662541.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `最新值` (int64): -
- `涨跌幅` (float64): 注意单位: %
- `近3月涨跌幅` (float64): 注意单位: %
- `近6月涨跌幅` (float64): 注意单位: %
- `近1年涨跌幅` (float64): 注意单位: %
- `近2年涨跌幅` (float64): 注意单位: %
- `近3年涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_construction_index_df = ak.macro_china_construction_index()
print(macro_china_construction_index_df)
```

**标签**: index, construction, 指数, 宏观数据, china, macro

---

#### ak.macro_china_construction_price_index

- **描述**: 建材价格指数数据, 数据区间从 20100615-至今
- **数据源**: https://data.eastmoney.com/cjsj/hyzs_list_EMI00237146.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `最新值` (int64): -
- `涨跌幅` (float64): 注意单位: %
- `近3月涨跌幅` (float64): 注意单位: %
- `近6月涨跌幅` (float64): 注意单位: %
- `近1年涨跌幅` (float64): 注意单位: %
- `近2年涨跌幅` (float64): 注意单位: %
- `近3年涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_construction_price_index_df = ak.macro_china_construction_price_index()
print(macro_china_construction_price_index_df)
```

**标签**: index, construction, 指数, 宏观数据, china, macro, price

---

#### ak.macro_china_lpi_index

- **描述**: 物流景气指数数据, 数据区间从 20130701-至今
- **数据源**: https://data.eastmoney.com/cjsj/hyzs_list_EMI00352262.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `最新值` (int64): -
- `涨跌幅` (float64): 注意单位: %
- `近3月涨跌幅` (float64): 注意单位: %
- `近6月涨跌幅` (float64): 注意单位: %
- `近1年涨跌幅` (float64): 注意单位: %
- `近2年涨跌幅` (float64): 注意单位: %
- `近3年涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_lpi_index_df = ak.macro_china_lpi_index()
print(macro_china_lpi_index_df)
```

**标签**: index, 指数, 宏观数据, china, lpi, macro

---

#### ak.macro_china_bdti_index

- **描述**: 原油运输指数数据, 数据区间从 20011227-至今
- **数据源**: https://data.eastmoney.com/cjsj/hyzs_list_EMI00107668.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `最新值` (int64): -
- `涨跌幅` (float64): 注意单位: %
- `近3月涨跌幅` (float64): 注意单位: %
- `近6月涨跌幅` (float64): 注意单位: %
- `近1年涨跌幅` (float64): 注意单位: %
- `近2年涨跌幅` (float64): 注意单位: %
- `近3年涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_bdti_index_df = ak.macro_china_bdti_index()
print(macro_china_bdti_index_df)
```

**标签**: index, bdti, 指数, 宏观数据, china, macro

---

#### ak.macro_china_bsi_index

- **描述**: 超灵便型船运价指数数据, 数据区间从 20060103-至今
- **数据源**: https://data.eastmoney.com/cjsj/hyzs_list_EMI00107667.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `最新值` (int64): -
- `涨跌幅` (float64): 注意单位: %
- `近3月涨跌幅` (float64): 注意单位: %
- `近6月涨跌幅` (float64): 注意单位: %
- `近1年涨跌幅` (float64): 注意单位: %
- `近2年涨跌幅` (float64): 注意单位: %
- `近3年涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_bsi_index_df = ak.macro_china_bsi_index()
print(macro_china_bsi_index_df)
```

**标签**: index, 指数, 宏观数据, bsi, china, macro

---

#### ak.macro_shipping_bci

- **描述**: 海岬型运费指数, 数据区间从 19990430-至今
- **数据源**: https://data.eastmoney.com/cjsj/hyzs_list_EMI00107666.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `最新值` (int64): -
- `涨跌幅` (float64): 注意单位: %
- `近3月涨跌幅` (float64): 注意单位: %
- `近6月涨跌幅` (float64): 注意单位: %
- `近1年涨跌幅` (float64): 注意单位: %
- `近2年涨跌幅` (float64): 注意单位: %
- `近3年涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_shipping_bci_df = ak.macro_shipping_bci()
print(macro_shipping_bci_df)
```

**标签**: 指数, 宏观数据, macro, bci, shipping

---

#### ak.macro_shipping_bdi

- **描述**: 波罗的海干散货指数, 数据区间从 19881019-至今
- **数据源**: https://data.eastmoney.com/cjsj/hyzs_list_EMI00107664.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `最新值` (int64): -
- `涨跌幅` (float64): 注意单位: %
- `近3月涨跌幅` (float64): 注意单位: %
- `近6月涨跌幅` (float64): 注意单位: %
- `近1年涨跌幅` (float64): 注意单位: %
- `近2年涨跌幅` (float64): 注意单位: %
- `近3年涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_shipping_bdi_df = ak.macro_shipping_bdi()
print(macro_shipping_bdi_df)
```

**标签**: bdi, 指数, 宏观数据, macro, shipping

---

#### ak.macro_shipping_bpi

- **描述**: 巴拿马型运费指数, 数据区间从 19981231-至今
- **数据源**: https://data.eastmoney.com/cjsj/hyzs_list_EMI00107665.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `最新值` (int64): -
- `涨跌幅` (float64): 注意单位: %
- `近3月涨跌幅` (float64): 注意单位: %
- `近6月涨跌幅` (float64): 注意单位: %
- `近1年涨跌幅` (float64): 注意单位: %
- `近2年涨跌幅` (float64): 注意单位: %
- `近3年涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_shipping_bpi_df = ak.macro_shipping_bpi()
print(macro_shipping_bpi_df)
```

**标签**: 指数, 宏观数据, macro, shipping, bpi

---

#### ak.macro_shipping_bcti

- **描述**: 成品油运输指数, 数据区间从 20011217-至今
- **数据源**: https://data.eastmoney.com/cjsj/hyzs_list_EMI00107669.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `最新值` (int64): -
- `涨跌幅` (float64): 注意单位: %
- `近3月涨跌幅` (float64): 注意单位: %
- `近6月涨跌幅` (float64): 注意单位: %
- `近1年涨跌幅` (float64): 注意单位: %
- `近2年涨跌幅` (float64): 注意单位: %
- `近3年涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_shipping_bcti_df = ak.macro_shipping_bcti()
print(macro_shipping_bcti_df)
```

**标签**: 指数, 宏观数据, macro, shipping, bcti

---

#### ak.macro_china_new_financial_credit

- **描述**: 中国新增信贷数据数据, 数据区间从 200801 至今, 月度数据
- **数据源**: http://data.eastmoney.com/cjsj/xzxd.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `月份` (object): -
- `当月` (float64): 注意单位: 亿元
- `当月-同比增长` (float64): 注意单位: %
- `当月-环比增长` (float64): 注意单位: %
- `累计` (float64): 注意单位: 亿元
- `累计-同比增长` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_new_financial_credit_df = ak.macro_china_new_financial_credit()
print(macro_china_new_financial_credit_df)
```

**标签**: financial, 宏观数据, china, macro, new, credit

---

#### ak.macro_china_cpi

- **描述**: 中国居民消费价格指数, 数据区间从 200801 至今, 月度数据
- **数据源**: http://data.eastmoney.com/cjsj/cpi.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `月份` (object): -
- `全国-当月` (float64): -
- `全国-同比增长` (float64): 注意单位: %
- `全国-环比增长` (float64): 注意单位: %
- `全国-累计` (float64): -
- `城市-当月` (float64): -
- `城市-同比增长` (float64): 注意单位: %
- `城市-环比增长` (float64): 注意单位: %
- `城市-累计` (float64): -
- `农村-当月` (float64): -
- `农村-同比增长` (float64): 注意单位: %
- `农村-环比增长` (float64): 注意单位: %
- `农村-累计` (float64): -

**示例代码**:
```python
import akshare as ak

macro_china_cpi_df = ak.macro_china_cpi()
print(macro_china_cpi_df)
```

**标签**: 指数, 宏观数据, china, cpi, macro

---

#### ak.macro_china_gdp

- **描述**: 中国国内生产总值, 数据区间从 200601 至今, 月度数据
- **数据源**: http://data.eastmoney.com/cjsj/gdp.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `季度` (object): -
- `国内生产总值-绝对值` (float64): 注意单位: 亿元
- `国内生产总值-同比增长` (float64): 注意单位: %
- `第一产业-绝对值` (float64): 注意单位: 亿元
- `第一产业-同比增长` (float64): 注意单位: %
- `第二产业-绝对值` (float64): 注意单位: 亿元
- `第二产业-同比增长` (float64): 注意单位: %
- `第三产业-绝对值` (float64): 注意单位: 亿元
- `第三产业-同比增长` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_gdp_df = ak.macro_china_gdp()
print(macro_china_gdp_df)
```

**标签**: china, gdp, macro, 宏观数据

---

#### ak.macro_china_ppi

- **描述**: 工业品出厂价格指数, 数据区间从 200601 至今, 月度数据
- **数据源**: http://data.eastmoney.com/cjsj/ppi.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `月份` (object): -
- `当月` (float64): -
- `当月同比增长` (float64): 注意单位: %
- `累计` (float64): -

**示例代码**:
```python
import akshare as ak

macro_china_ppi_df = ak.macro_china_ppi()
print(macro_china_ppi_df)
```

**标签**: 指数, 宏观数据, ppi, china, macro

---

#### ak.macro_china_pmi

- **描述**: 采购经理人指数, 数据区间从 200801 至今, 月度数据
- **数据源**: http://data.eastmoney.com/cjsj/pmi.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `月份` (object): -
- `制造业-指数` (float64): -
- `制造业-同比增长` (float64): 注意单位: %
- `非制造业-指数` (float64): -
- `非制造业-同比增长` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_pmi_df = ak.macro_china_pmi()
print(macro_china_pmi_df)
```

**标签**: pmi, 指数, 宏观数据, china, macro

---

#### ak.macro_china_gdzctz

- **描述**: 中国城镇固定资产投资, 数据区间从 200802 至今, 月度数据
- **数据源**: http://data.eastmoney.com/cjsj/gdzctz.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `月份` (object): -
- `当月` (float64): 注意单位: 亿元
- `同比增长` (float64): 注意单位: %
- `环比增长` (float64): 注意单位: %
- `自年初累计` (float64): 注意单位: 亿元

**示例代码**:
```python
import akshare as ak

macro_china_gdzctz_df = ak.macro_china_gdzctz()
print(macro_china_gdzctz_df)
```

**标签**: china, gdzctz, macro, 宏观数据

---

#### ak.macro_china_hgjck

- **描述**: 中国海关进出口增减情况一览表, 数据区间从 200801 至今, 月度数据
- **数据源**: https://data.eastmoney.com/cjsj/hgjck.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `月份` (object): -
- `当月出口额-金额` (float64): 注意单位: 亿美元
- `当月出口额-同比增长` (float64): 注意单位: %
- `当月出口额-环比增长` (float64): 注意单位: %
- `当月进口额-金额` (float64): 注意单位: 亿美元
- `当月进口额-同比增长` (float64): 注意单位: %
- `当月进口额-环比增长` (float64): 注意单位: %
- `累计出口额-金额` (float64): 注意单位: 亿美元
- `累计出口额-同比增长` (float64): 注意单位: %
- `累计进口额-金额` (float64): 注意单位: 亿美元
- `累计进口额-同比增长` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_hgjck_df = ak.macro_china_hgjck()
print(macro_china_hgjck_df)
```

**标签**: china, hgjck, macro, 宏观数据

---

#### ak.macro_china_czsr

- **描述**: 中国财政收入, 数据区间从 200801 至今, 月度数据
- **数据源**: http://data.eastmoney.com/cjsj/czsr.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `月份` (object): -
- `当月` (float64): 注意单位: 亿元
- `当月-同比增长` (float64): 注意单位: %
- `当月-环比增长` (float64): 注意单位: %
- `累计` (float64): 注意单位: 亿元
- `累计-同比增长` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_czsr_df = ak.macro_china_czsr()
print(macro_china_czsr_df)
```

**标签**: china, macro, 宏观数据, czsr

---

#### ak.macro_china_whxd

- **描述**: 外汇贷款数据, 数据区间从 200802 至今, 月度数据
- **数据源**: http://data.eastmoney.com/cjsj/whxd.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `月份` (object): -
- `当月` (float64): 注意单位: 亿美元
- `同比增长` (float64): 注意单位: %
- `环比增长` (float64): 注意单位: %
- `累计` (float64): 注意单位: 亿美元

**示例代码**:
```python
import akshare as ak

macro_china_whxd_df = ak.macro_china_whxd()
print(macro_china_whxd_df)
```

**标签**: 外汇, whxd, 宏观数据, china, macro

---

#### ak.macro_china_wbck

- **描述**: 本外币存款, 数据区间从 200802 至今, 月度数据
- **数据源**: http://data.eastmoney.com/cjsj/wbck.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `月份` (object): -
- `当月` (float64): 注意单位: 亿元
- `同比增长` (float64): 注意单位: %
- `环比增长` (float64): 注意单位: %
- `累计` (float64): 注意单位: 亿元

**示例代码**:
```python
import akshare as ak

macro_china_wbck_df = ak.macro_china_wbck()
print(macro_china_wbck_df)
```

**标签**: china, wbck, macro, 宏观数据

---

#### ak.macro_china_bond_public

- **描述**: 中国外汇交易中心暨全国银行间同业拆借中心-债券信息披露-新债发行; 近期债券发行数据
- **数据源**: https://www.chinamoney.com.cn/chinese/xzjfx/
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `债券全称` (object): -
- `债券类型` (object): -
- `发行日期` (object): -
- `计息方式` (object): -
- `价格` (float64): 注意单位: 元
- `债券期限` (object): -
- `计划发行量` (float64): 注意单位: 亿元
- `债券评级` (object): -

**示例代码**:
```python
import akshare as ak

macro_china_bond_public_df = ak.macro_china_bond_public()
print(macro_china_bond_public_df)
```

**标签**: 外汇, public, 宏观数据, bond, china, macro, 债券

---

#### ak.macro_china_xfzxx

- **描述**: 东方财富网-消费者信心指数
- **数据源**: https://data.eastmoney.com/cjsj/xfzxx.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `月份` (object): -
- `消费者信心指数-指数值` (float64): -
- `消费者信心指数-同比增长` (float64): 注意单位: %
- `消费者信心指数-环比增长` (float64): 注意单位: %
- `消费者满意指数-指数值` (float64): -
- `消费者满意指数-同比增长` (float64): 注意单位: %
- `消费者满意指数-环比增长` (float64): 注意单位: %
- `消费者预期指数-指数值` (float64): -
- `消费者预期指数-同比增长` (float64): 注意单位: %
- `消费者预期指数-环比增长` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_xfzxx_df = ak.macro_china_xfzxx()
print(macro_china_xfzxx_df)
```

**标签**: xfzxx, 指数, 宏观数据, china, macro

---

#### ak.macro_china_reserve_requirement_ratio

- **描述**: 国家统计局-存款准备金率
- **数据源**: https://data.eastmoney.com/cjsj/ckzbj.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `公布时间` (object): XXXX年X月
- `生效时间` (object): XXXX年X月
- `大型金融机构-调整前` (float64): 注意单位: %
- `大型金融机构-调整后` (float64): 注意单位: %
- `大型金融机构-调整幅度` (float64): 注意单位: %
- `中小金融机构-调整前` (float64): 注意单位: %
- `中小金融机构-调整后` (float64): 注意单位: %
- `中小金融机构-调整幅度` (float64): 注意单位: %
- `消息公布次日指数涨跌-上证` (float64): 注意单位: %
- `消息公布次日指数涨跌-深证` (float64): 注意单位: %
- `备注` (object): -

**示例代码**:
```python
import akshare as ak

macro_china_reserve_requirement_ratio_df = ak.macro_china_reserve_requirement_ratio()
print(macro_china_reserve_requirement_ratio_df)
```

**标签**: ratio, requirement, 宏观数据, china, macro, reserve

---

#### ak.macro_china_consumer_goods_retail

- **描述**: 东方财富-经济数据-社会消费品零售总额
- **数据源**: http://data.eastmoney.com/cjsj/xfp.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `月份` (object): -
- `当月` (float64): 注意单位: 亿元
- `同比增长` (float64): 注意单位: %
- `环比增长` (float64): 注意单位: %
- `累计` (float64): 注意单位: 亿元
- `累计-同比增长` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_consumer_goods_retail_df = ak.macro_china_consumer_goods_retail()
print(macro_china_consumer_goods_retail_df)
```

**标签**: 宏观数据, china, retail, goods, macro, consumer

---

#### ak.macro_china_society_electricity

- **描述**: 国家统计局-全社会用电分类情况表
- **数据源**: http://finance.sina.com.cn/mac/#industry-6-0-31-1
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `统计时间` (object): -
- `全社会用电量` (float64): 注意单位: 万千瓦时
- `全社会用电量同比` (float64): 注意单位: %
- `各行业用电量合计` (float64): 注意单位: 万千瓦时
- `各行业用电量合计同比` (float64): 注意单位: %
- `第一产业用电量` (float64): 注意单位: 万千瓦时
- `第一产业用电量同比` (float64): 注意单位: %
- `第二产业用电量` (float64): 注意单位: 万千瓦时
- `第二产业用电量同比` (float64): 注意单位: %
- `第三产业用电量` (float64): 注意单位: 万千瓦时
- `第三产业用电量同比` (float64): 注意单位: %
- `城乡居民生活用电量合计` (float64): 注意单位: 万千瓦时
- `城乡居民生活用电量合计同比` (float64): 注意单位: %
- `城镇居民用电量` (float64): 注意单位: 万千瓦时
- `城镇居民用电量同比` (float64): 注意单位: %
- `乡村居民用电量` (float64): 注意单位: 万千瓦时
- `乡村居民用电量同比` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_society_electricity_df = ak.macro_china_society_electricity()
print(macro_china_society_electricity_df)
```

**标签**: society, 宏观数据, china, macro, electricity

---

#### ak.macro_china_society_traffic_volume

- **描述**: 国家统计局-全社会客货运输量-非累计
- **数据源**: http://finance.sina.com.cn/mac/#industry-10-0-31-1
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `统计时间` (object): 年月
- `统计对象` (object): -
- `货运量` (float64): 注意单位: 亿吨
- `货运量同比增长` (float64): 注意单位: %
- `货物周转量` (float64): 注意单位: 亿
- `公里货物周转量同比增长` (float64): 注意单位: %
- `客运量` (float64): 注意单位: 亿人
- `客运量同比增长` (float64): 注意单位: %
- `旅客周转量` (float64): 注意单位: 亿
- `公里旅客周转量同比增长` (float64): 注意单位: %
- `沿海主要港口货物吞吐量` (float64): 注意单位: 亿吨
- `沿海主要港口货物吞吐量同比增长` (float64): 注意单位: %
- `其中:外贸货物吞吐量` (float64): 注意单位: 亿吨
- `其中:外贸货物吞吐量同比增长` (float64): 注意单位: %
- `民航总周转量` (float64): 注意单位: 亿
- `公里民航总周转` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_society_traffic_volume_df = ak.macro_china_society_traffic_volume()
print(macro_china_society_traffic_volume_df)
```

**标签**: society, 宏观数据, china, volume, traffic, macro

---

#### ak.macro_china_postal_telecommunicational

- **描述**: 国家统计局-邮电业务基本情况-非累计
- **数据源**: http://finance.sina.com.cn/mac/#industry-11-0-31-1
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `统计时间` (str): 年月
- `邮电业务总量` (float): 注意单位: 亿元
- `邮电业务总量同比增长` (float): 注意单位: %
- `邮政业务总量` (float): 注意单位: 亿元
- `邮政业务总量同比增长` (float): 注意单位: %
- `电信业务总量` (float): 注意单位: 亿元
- `电信业务总量同比增长` (float): 注意单位: %
- `函件总数` (float): 注意单位: 万件
- `函件总数同比增长` (float): 注意单位: %
- `包件` (float): 注意单位: 万件
- `包件同比增长` (float): 注意单位: %
- `特快专递` (float): 注意单位: 万件
- `特快专递同比增长` (float): 注意单位: %
- `汇票` (float): 注意单位: 万张
- `汇票同比增长` (float): 注意单位: %
- `订销报纸累计数` (float): 注意单位: 万份
- `订销报纸累计数同比增长` (float): 注意单位: %
- `订销杂志累计数` (float): 注意单位: 万份
- `订销杂志累计数同比增长` (float): 注意单位: %
- `集邮业务` (float): 注意单位: 万枚
- `集邮业务同比增长` (float): 注意单位: %
- `邮政储蓄期末余额` (float): 注意单位: 亿元
- `邮政储蓄期末余额同比增长` (float): 注意单位: %
- `长途电话通话时长` (float): 注意单位: 万
- `钟长途电话通话时长同比增长` (float): 注意单位: %
- `本地电话期末用户数` (float): 注意单位: %
- `本地电话期末用户数同比增长` (float): 注意单位: %
- `城市电话用户数` (float): 注意单位: 万户
- `城市电话用户数同比增长` (float): 注意单位: %
- `乡村电话用户数` (float): 注意单位: 万户
- `乡村电话用户数同比增长` (float): 注意单位: %
- `无线寻呼用户数` (float): 注意单位: 万户
- `无线寻呼用户数同比增长` (float): 注意单位: %
- `移动电话用户数` (float): 注意单位: 万户
- `移动电话用户数同比增长` (float): 注意单位: %
- `固定电话用` (float): 注意单位: 万户
- `固定电话用户数同比增长` (float): 注意单位: %
- `城市住宅电话用户` (float): 注意单位: 万户
- `城市住宅电话用户同比增长` (float): 注意单位: %
- `乡村住宅电话用户` (float): 注意单位: 万户
- `乡村住宅电话用户同比增长` (float): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_postal_telecommunicational_df = ak.macro_china_postal_telecommunicational()
print(macro_china_postal_telecommunicational_df)
```

**标签**: 宏观数据, postal, china, telecommunicational, macro

---

#### ak.macro_china_international_tourism_fx

- **描述**: 国家统计局-国际旅游外汇收入构成
- **数据源**: http://finance.sina.com.cn/mac/#industry-15-0-31-3
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `统计年度` (object): 年
- `指标` (object): -
- `数量` (float64): 注意单位: 百万美元
- `比重` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_international_tourism_fx_df = ak.macro_china_international_tourism_fx()
print(macro_china_international_tourism_fx_df)
```

**标签**: 外汇, tourism, 宏观数据, china, macro, international, fx

---

#### ak.macro_china_passenger_load_factor

- **描述**: 国家统计局-民航客座率及载运率
- **数据源**: http://finance.sina.com.cn/mac/#industry-20-0-31-1
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `统计年度` (object): 年月
- `客座率` (float64): 注意单位: %
- `载运率` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_passenger_load_factor_df = ak.macro_china_passenger_load_factor()
print(macro_china_passenger_load_factor_df)
```

**标签**: load, factor, 宏观数据, china, macro, passenger

---

#### ak.macro_china_freight_index

- **描述**: 新浪财经-中国宏观经济数据-航贸运价指数
- **数据源**: http://finance.sina.com.cn/mac/#industry-22-0-31-2
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `截止日期` (object): 年月
- `波罗的海好望角型船运价指数BCI` (float64): -
- `灵便型船综合运价指数BHMI` (float64): -
- `波罗的海超级大灵便型船BSI指数` (float64): -
- `波罗的海综合运价指数BDI` (float64): -
- `HRCI国际集装箱租船指数` (float64): -
- `油轮运价指数成品油运价指数BCTI` (float64): -
- `油轮运价指数原油运价指数BDTI` (float64): -

**示例代码**:
```python
import akshare as ak

macro_china_freight_index_df = ak.macro_china_freight_index()
print(macro_china_freight_index_df)
```

**标签**: freight, index, 宏观, 指数, 宏观数据, china, macro

---

#### ak.macro_china_central_bank_balance

- **描述**: 新浪财经-中国宏观经济数据-央行货币当局资产负债
- **数据源**: http://finance.sina.com.cn/mac/#fininfo-8-0-31-2
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `统计时间` (object): 年月
- `国外资产` (float64): 注意单位: 亿元
- `外汇` (float64): 注意单位: 亿元
- `货币黄金` (float64): 注意单位: 亿元
- `其他国外资产` (float64): 注意单位: 亿元
- `对政府债权` (float64): 注意单位: 亿元
- `其中:中央政府` (float64): 注意单位: 亿元
- `对其他存款性公司债权` (float64): 注意单位: 亿元
- `对其他金融性公司债权` (float64): 注意单位: 亿元
- `对非货币金融机构债权` (float64): 注意单位: 亿元
- `对非金融性公司债权` (float64): 注意单位: 亿元
- `其他资产` (float64): 注意单位: 亿元
- `总资产` (float64): 注意单位: 亿元
- `储备货币` (float64): 注意单位: 亿元
- `发行货币` (float64): 注意单位: 亿元
- `金融性公司存款` (float64): 注意单位: 亿元
- `其他存款性公司` (float64): 注意单位: 亿元
- `其他金融性公司` (float64): 注意单位: 亿元
- `对金融机构负债` (float64): 注意单位: 亿元
- `准备金存款` (float64): 注意单位: 亿元
- `非金融性公司存款` (float64): 注意单位: 亿元
- `活期存款` (float64): 注意单位: 亿元
- `债券` (float64): 注意单位: 亿元
- `国外负债` (float64): 注意单位: 亿元
- `政府存款` (float64): 注意单位: 亿元
- `自有资金` (float64): 注意单位: 亿元
- `其他负债` (float64): 注意单位: 亿元
- `总负债` (float64): 注意单位: 亿元

**示例代码**:
```python
import akshare as ak

macro_china_central_bank_balance_df = ak.macro_china_central_bank_balance()
print(macro_china_central_bank_balance_df)
```

**标签**: balance, 宏观, bank, 宏观数据, china, macro, central

---

#### ak.macro_china_insurance

- **描述**: 新浪财经-中国宏观经济数据-保险业经营情况
- **数据源**: http://finance.sina.com.cn/mac/#fininfo-19-0-31-3
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `统计时间` (object): 年月
- `省市地区` (object): 地区
- `原保险保费收入` (float64): 注意单位: 万元
- `财产险保费收入` (float64): 注意单位: 万元
- `人身险保费收入` (float64): 注意单位: 万元
- `人身险-寿险保费收入` (float64): 注意单位: 万元
- `人身险-健康险保费收入` (float64): 注意单位: 万元
- `人身险-意外险保费收入` (float64): 注意单位: 万元
- `养老保险公司企业年金缴费` (float64): 注意单位: 万元
- `原保险赔付支出` (float64): 注意单位: 万元
- `财产险保费赔付支出` (float64): 注意单位: 万元
- `人身险保费赔付支出` (float64): 注意单位: 万元
- `人身险-寿险赔付支出` (float64): 注意单位: 万元
- `人身险-健康险赔付支出` (float64): 注意单位: 万元
- `人身险-意外险赔付支出` (float64): 注意单位: 万元
- `业务及管理费` (float64): 注意单位: 万元
- `银行存款` (float64): 注意单位: 万元
- `投资` (float64): 注意单位: 万元
- `资产总额` (float64): 注意单位: 万元
- `养老保险公司企业年金受托管理资产` (float64): 注意单位: 万元
- `养老保险公司企业年金投资管理资产` (float64): 注意单位: 万元

**示例代码**:
```python
import akshare as ak

macro_china_insurance_df = ak.macro_china_insurance()
print(macro_china_insurance_df)
```

**标签**: insurance, 宏观, 宏观数据, china, macro

---

#### ak.macro_china_supply_of_money

- **描述**: 新浪财经-中国宏观经济数据-货币供应量
- **数据源**: http://finance.sina.com.cn/mac/#fininfo-1-0-31-1
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `统计时间` (object): 年月
- `货币和准货币（广义货币M2）` (float64): 注意单位: 亿元
- `货币和准货币（广义货币M2）同比增长` (float64): 注意单位: %
- `货币(狭义货币M1)` (float64): 注意单位: 亿元
- `货币(狭义货币M1)同比增长` (float64): 注意单位: %
- `流通中现金(M0)` (float64): 注意单位: 亿元
- `流通中现金(M0)同比增长` (float64): 注意单位: %
- `活期存款` (float64): 注意单位: 亿元
- `活期存款同比增长` (float64): 注意单位: %
- `准货币` (float64): 注意单位: 亿元
- `准货币同比增长` (float64): 注意单位: %
- `定期存款` (float64): 注意单位: 亿元
- `定期存款同比增长` (float64): 注意单位: %
- `储蓄存款出` (float64): 注意单位: 亿元
- `储蓄存款同比增长` (float64): 注意单位: %
- `其他存款` (float64): 注意单位: 亿元
- `其他存款同比增长` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_china_supply_of_money_df = ak.macro_china_supply_of_money()
print(macro_china_supply_of_money_df)
```

**标签**: money, 宏观, supply, 宏观数据, china, macro, of

---

#### ak.macro_china_swap_rate

- **描述**: 国家统计局-FR007利率互换曲线历史数据
- **数据源**: https://www.chinamoney.com.cn/chinese/bkcurvfxhis/?cfgItemType=72&curveType=FR007
- **使用限制**: 单次返回所有历史数据, 该接口只能获取近一年的数据的数据，其中每次只能获取一个月的数据

**输入参数**:
- `start_date` (str)*: start_date="20231128"；注意时间间隔
- `end_date` (str)*: end_date="20231130"

**输出字段**:
- `日期` (object): -
- `曲线名称` (object): -
- `时刻` (object): -
- `价格类型` (object): -
- `1M` (float64): -
- `3M` (float64): -
- `6M` (float64): -
- `9M` (float64): -
- `1Y` (float64): -
- `2Y` (float64): -
- `3Y` (float64): -
- `4Y` (float64): -
- `5Y` (float64): -
- `7Y` (float64): -
- `10Y` (float64): -

**示例代码**:
```python
import akshare as ak

macro_china_swap_rate_df = ak.macro_china_swap_rate(start_date="20240501", end_date="20240531")
print(macro_china_swap_rate_df)
```

**标签**: swap, 宏观数据, china, macro, 历史, rate

---

#### ak.macro_china_foreign_exchange_gold

- **描述**: 国家统计局-央行黄金和外汇储备, 比东财接口数据时间长
- **数据源**: http://finance.sina.com.cn/mac/#fininfo-5-0-31-2
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `统计时间` (object): 年月
- `黄金储备` (float64): 注意单位: 万盎司
- `国家外汇储备` (float64): 注意单位: 亿美元

**示例代码**:
```python
import akshare as ak

macro_china_foreign_exchange_gold_df = ak.macro_china_foreign_exchange_gold()
print(macro_china_foreign_exchange_gold_df)
```

**标签**: 外汇, exchange, gold, 宏观数据, china, macro, foreign

---

#### ak.macro_china_retail_price_index

- **描述**: 国家统计局-商品零售价格指数
- **数据源**: http://finance.sina.com.cn/mac/#price-12-0-31-1
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `统计月份` (object): 年月
- `居民消费项目` (object): -
- `零售商品价格指数` (float64): -

**示例代码**:
```python
import akshare as ak

macro_china_retail_price_index_df = ak.macro_china_retail_price_index()
print(macro_china_retail_price_index_df)
```

**标签**: index, 指数, 宏观数据, china, retail, macro, price

---

#### ak.macro_china_real_estate

- **描述**: 国家统计局-国房景气指数
- **数据源**: http://data.eastmoney.com/cjsj/hyzs_list_EMM00121987.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `最新值` (float64): -
- `涨跌幅` (float64): -
- `近3月涨跌幅` (float64): -
- `近6月涨跌幅` (float64): -
- `近1年涨跌幅` (float64): -
- `近2年涨跌幅` (float64): -
- `近3年涨跌幅` (float64): -

**示例代码**:
```python
import akshare as ak

macro_china_real_estate_df = ak.macro_china_real_estate()
print(macro_china_real_estate_df)
```

**标签**: real, 指数, 宏观数据, china, macro, estate

---

#### ak.macro_china_fx_gold

- **描述**: 中国外汇和黄金储备, 数据区间从 200801 至今, 月度数据
- **数据源**: http://data.eastmoney.com/cjsj/hjwh.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `月份` (object): 年度和月份
- `黄金储备-数值` (float64): 注意单位: 万盎司
- `黄金储备-同比` (float64): 注意单位: 万盎司
- `黄金储备-环比` (float64): 注意单位: 万盎司
- `国家外汇储备-数值` (float64): 注意单位: 亿美元
- `国家外汇储备-同比` (float64): 注意单位: 亿美元
- `国家外汇储备-环比` (float64): 注意单位: 亿美元

**示例代码**:
```python
import akshare as ak

macro_china_fx_gold_df = ak.macro_china_fx_gold()
print(macro_china_fx_gold_df)
```

**标签**: 外汇, gold, 宏观数据, china, macro, fx

---

#### ak.macro_china_money_supply

- **描述**: 东方财富-经济数据-中国宏观-中国货币供应量; 数据区间从 200801 至今, 月度数据
- **数据源**: http://data.eastmoney.com/cjsj/hbgyl.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `月份` (object): 年度和月份
- `货币和准货币(M2)-数量(亿元)` (float64): -
- `货币和准货币(M2)-同比增长` (float64): -
- `货币和准货币(M2)-环比增长` (float64): -
- `货币(M1)-数量(亿元)` (float64): -
- `货币(M1)-同比增长` (float64): -
- `货币(M1)-环比增长` (float64): -
- `流通中的现金(M0)-数量(亿元)` (float64): -
- `流通中的现金(M0)-同比增长` (float64): -
- `流通中的现金(M0)-环比增长` (float64): -

**示例代码**:
```python
import akshare as ak

macro_china_money_supply_df = ak.macro_china_money_supply()
print(macro_china_money_supply_df)
```

**标签**: money, 宏观, supply, 宏观数据, china, macro

---

#### ak.macro_china_stock_market_cap

- **描述**: 全国股票交易统计表, 数据区间从 200801 至今, 月度数据
- **数据源**: http://data.eastmoney.com/cjsj/gpjytj.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `数据日期` (object): 年度和月份
- `发行总股本-上海` (float64): 注意单位: 亿元
- `发行总股本-深圳` (float64): 注意单位: 亿元
- `市价总值-上海` (float64): 注意单位: 亿元
- `市价总值-深圳` (float64): 注意单位: 亿元
- `成交金额-上海` (float64): 注意单位: 亿元
- `成交金额-深圳` (float64): 注意单位: 亿元
- `成交量-上海` (float64): -
- `成交量-深圳` (float64): -
- `A股最高综合股价指数-上海` (float64): -
- `A股最高综合股价指数-深圳` (float64): -
- `A股最低综合股价指数-上海` (float64): -
- `A股最低综合股价指数-深圳` (float64): -

**示例代码**:
```python
import akshare as ak

macro_china_stock_market_cap_df = ak.macro_china_stock_market_cap()
print(macro_china_stock_market_cap_df)
```

**标签**: stock, cap, 宏观数据, china, market, macro, 股票

---

#### ak.macro_china_shibor_all

- **描述**: 上海银行业同业拆借报告, 数据区间从 20170317-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_shibor
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `O/N-定价` (float64): -
- `O/N-涨跌幅` (float64): 单位: 点
- `1W-定价` (float64): -
- `1W-涨跌幅` (float64): 单位: 点
- `2W-定价` (float64): -
- `2W-涨跌幅` (float64): 单位: 点
- `1M-定价` (float64): -
- `1M-涨跌幅` (float64): 单位: 点
- `3M-定价` (float64): -
- `3M-涨跌幅` (float64): 单位: 点
- `6M-定价` (float64): -
- `6M-涨跌幅` (float64): 单位: 点
- `9M-定价` (float64): -
- `9M-涨跌幅` (float64): 单位: 点
- `1Y-定价` (float64): -
- `1Y-涨跌幅` (float): 单位: 点
- `ON-定价` (float64): -
- `ON-涨跌幅` (float64): 单位: 点
- `2M-定价` (float64): -
- `2M-涨跌幅` (float64): 单位: 点

**示例代码**:
```python
import akshare as ak

macro_china_shibor_all_df = ak.macro_china_shibor_all()
print(macro_china_shibor_all_df)
```

**标签**: 宏观数据, china, shibor, macro, all

---

#### ak.macro_china_hk_market_info

- **描述**: 香港同业拆借报告, 数据区间从 20170320-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_hk_market_info
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): 日期
- `O/N-定价` (float64): -
- `O/N-涨跌幅` (float64): 单位: 点
- `1W-定价` (float64): -
- `1W-涨跌幅` (float64): 单位: 点
- `2W-定价` (float64): -
- `2W-涨跌幅` (float64): 单位: 点
- `1M-定价` (float64): -
- `1M-涨跌幅` (float64): 单位: 点
- `3M-定价` (float64): -
- `3M-涨跌幅` (float64): 单位: 点
- `6M-定价` (float64): -
- `6M-涨跌幅` (float64): 单位: 点
- `9M-定价` (float64): -
- `9M-涨跌幅` (float64): 单位: 点
- `1Y-定价` (float64): -
- `1Y-涨跌幅` (float64): 单位: 点
- `ON-定价` (float64): -
- `ON-涨跌幅` (float64): 单位: 点
- `2M-定价` (float64): -
- `2M-涨跌幅` (float64): 单位: 点

**示例代码**:
```python
import akshare as ak

macro_china_hk_market_info_df = ak.macro_china_hk_market_info()
print(macro_china_hk_market_info_df)
```

**标签**: 宏观数据, hk, china, info, market, macro

---

#### ak.macro_china_daily_energy

- **描述**: 中国日度沿海六大电库存数据, 数据区间从20160101-至今, 不再更新, 只能获得历史数据
- **数据源**: https://datacenter.jin10.com/reportType/dc_qihuo_energy_report
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `沿海六大电库存` (float64): -
- `日耗` (float64): -
- `存煤可用天数` (float64): -

**示例代码**:
```python
import akshare as ak

macro_china_daily_energy_df = ak.macro_china_daily_energy()
print(macro_china_daily_energy_df)
```

**标签**: 宏观数据, china, energy, macro, daily, 历史

---

#### ak.macro_china_rmb

- **描述**: 中国人民币汇率中间价报告, 数据区间从 20170103-20210513
- **数据源**: https://datacenter.jin10.com/reportType/dc_rmb_data
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): 日期
- `美元/人民币_中间价` (float64): -
- `美元/人民币_涨跌幅` (float64): 单位: 点
- `欧元/人民币_中间价` (float64): -
- `欧元/人民币_涨跌幅` (float64): 单位: 点
- `100日元/人民币_中间价` (float64): -
- `100日元/人民币_涨跌幅` (float64): 单位: 点对
- `港元/人民币_中间价` (float64): -
- `港元/人民币_涨跌幅` (float64): 单位: 点
- `英镑/人民币_中间价` (float64): -
- `英镑/人民币_涨跌幅` (float64): 单位: 点
- `澳元/人民币_中间价` (float64): -
- `澳元/人民币_涨跌幅` (float64): 单位: 点
- `新西兰元/人民币_中间价` (float64): -
- `新西兰元/人民币_涨跌幅` (float64): 单位: 点
- `新加坡元/人民币_中间价` (float64): -
- `新加坡元/人民币_涨跌幅` (float64): 单位: 点
- `瑞郎/人民币_中间价` (float64): -
- `瑞郎/人民币_涨跌幅` (float64): 单位: 点
- `加元/人民币_中间价` (float64): -
- `加元/人民币_涨跌幅` (float64): 单位: 点
- `人民币/马来西亚林吉特_中间价` (float64): -
- `人民币/马来西亚林吉特_涨跌幅` (float64): 单位: 点
- `人民币/俄罗斯卢布_中间价` (float64): -
- `人民币/俄罗斯卢布_涨跌幅` (float64): 单位: 点
- `人民币/南非兰特_中间价` (float64): -
- `人民币/南非兰特_涨跌幅` (float64): 单位: 点
- `人民币/韩元_中间价` (float64): -
- `人民币/韩元_涨跌幅` (float64): 单位: 点
- `人民币/阿联酋迪拉姆_中间价` (float64): -
- `人民币/阿联酋迪拉姆_涨跌幅` (float64): 单位: 点
- `人民币/沙特里亚尔_中间价` (float64): -
- `人民币/沙特里亚尔_涨跌幅` (float64): 单位: 点
- `人民币/匈牙利福林_中间价` (float64): -
- `人民币/匈牙利福林_涨跌幅` (float64): 单位: 点
- `人民币/波兰兹罗提_中间价` (float64): -
- `人民币/波兰兹罗提_涨跌幅` (float64): 单位: 点
- `人民币/丹麦克朗_中间价` (float64): -
- `人民币/丹麦克朗_涨跌幅` (float64): 单位: 点
- `人民币/瑞典克朗_中间价` (float64): -
- `人民币/瑞典克朗_涨跌幅` (float64): 单位: 点
- `人民币/丹麦克朗_中间价` (float64): -
- `人民币/丹麦克朗_涨跌幅` (float64): 单位: 点
- `人民币/挪威克朗_中间价` (float64): -
- `人民币/挪威克朗_涨跌幅` (float64): 单位: 点
- `人民币/土耳其里拉_中间价` (float64): -
- `人民币/土耳其里拉_涨跌幅` (float64): 单位: 点
- `人民币/墨西哥比索_中间价` (float64): -
- `人民币/墨西哥比索_涨跌幅` (float64): 单位: 点
- `人民币/泰铢_中间价` (float64): -
- `人民币/泰铢_涨跌幅` (float64): 单位: 点

**示例代码**:
```python
import akshare as ak

macro_china_rmb_df = ak.macro_china_rmb()
print(macro_china_rmb_df)
```

**标签**: china, rmb, macro, 宏观数据

---

#### ak.macro_china_market_margin_sz

- **描述**: 深圳融资融券报告, 数据区间从 20100331-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_market_margin_sz
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `融资买入额` (float64): 注意单位: 元
- `融资余额` (float64): 注意单位: 元
- `融券卖出量` (float64): 注意单位: 股
- `融券余量` (float64): 注意单位: 股
- `融券余额` (float64): 注意单位: 元
- `融资融券余额` (float64): 注意单位: 元

**示例代码**:
```python
import akshare as ak

macro_china_market_margin_sz_df = ak.macro_china_market_margin_sz()
print(macro_china_market_margin_sz_df)
```

**标签**: 宏观数据, china, market, macro, sz, margin

---

#### ak.macro_china_market_margin_sh

- **描述**: 上海融资融券报告, 数据区间从 20100331-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_market_margin_sse
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): 日期
- `融资余额` (int64): 注意单位：元
- `融资买入额` (int64): 注意单位：元
- `融券余量` (int64): 注意单位：股
- `融券余额` (int64): 注意单位：元
- `融券卖出量` (int64): 注意单位：股
- `融资融券余额` (int64): 注意单位：元

**示例代码**:
```python
import akshare as ak

macro_china_market_margin_sh_df = ak.macro_china_market_margin_sh()
print(macro_china_market_margin_sh_df)
```

**标签**: 宏观数据, china, market, macro, sh, margin

---

#### ak.macro_china_au_report

- **描述**: 上海黄金交易所报告, 数据区间从 20140905-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_sge_report
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `商品` (object): -
- `开盘价` (float64): -
- `最高价` (float64): -
- `最低价` (float64): -
- `收盘价` (float64): -
- `涨跌` (float64): -
- `涨跌幅` (float64): -
- `加权平均价` (float64): -
- `成交量` (float64): -
- `成交金额` (float64): -
- `持仓量` (float64): -
- `交收方向` (object): -
- `交收量` (float64): -

**示例代码**:
```python
import akshare as ak

macro_china_au_report_df = ak.macro_china_au_report()
print(macro_china_au_report_df)
```

**标签**: report, au, 宏观数据, china, macro

---

#### ak.macro_china_nbs_nation

- **描述**: 国家统计局全国数据通用接口，包括月度数据、季度数据、年度数据，具体指标见数据官网。
- **数据源**: https://data.stats.gov.cn/easyquery.htm
- **使用限制**: 根据参数返回指定数据

**输入参数**:
- `kind` (str)*: 数据类别，包括：月度数据、季度数据、年度数据。
- `path` (str)*: 数据路径， 需与kind参数匹配，具体见官网，多层级之间使用  > 连接 。<br> 示例：<br>    国民经济核算 > 支出法国内生产总值<br>   人口 > 总人口<br>   金融业 > 保险系统机构、人员数 > 保险系统机构数
- `period` (str)*: 时间区间 <br/>参考格式如下(英文逗号分割，且不能有多余空格)：<br/>    月：201201,201205<br/>    季：2012A,2012B,2012C,2012D<br/>    年：2012,2013 <br>    至今：2013-<br>    最近：last10

**输出字段**:
- `-` (-): -

**示例代码**:
```python
import akshare as ak

macro_china_nbs_nation_df = ak.macro_china_nbs_nation(kind="年度数据", path="人口 > 总人口", period="LAST5")
print(macro_china_nbs_nation_df)
```

**标签**: 宏观数据, china, nbs, macro, nation

---

#### ak.macro_china_nbs_region

- **描述**: 国家统计局地区数据通用接口，包括分省月度数据、分省季度数据、分省年度数据、主要城市月度价格、主要城市年度数据、港澳台月度数据、港澳台年度数据，具体指标见数据官网。
- **数据源**: https://data.stats.gov.cn/easyquery.htm
- **使用限制**: 根据参数返回指定数据

**输入参数**:
- `kind` (str)*: 数据类别，包括：分省月度数据、分省季度数据、分省年度数据、主要城市月度价格、主要城市年度数据、港澳台月度数据、港澳台年度数据。
- `path` (str)*: 数据路径， 需与kind匹配，具体见官网，多层级之间使用  > 连接 。<br> 示例：<br>   国民经济核算 > 地区生产总值<br>   财政 > 地方财政收入
- `indicator` (Union[str, None])*: 指定指标，表示在当前path下可选择的指标。在指定region参数的情况下，此参数可以设置为None，此时将获取指定地区下所有可选指标的值。indicator和region参数不能同时为None。
- `region` (Union[str, None])*: 指定地区，为可选指标。指定时表示仅获取当前地区下的数据。
- `period` (str)*: 时间区间<br/>参考格式如下(英文逗号分割，且不能有多余空格)：<br/>    月：201201,201205<br/>    季：2012A,2012B,2012C,2012D<br/>    年：2012,2013 <br>    至今：2013-<br>    最近：last10

**输出字段**:
- `-` (-): -

**示例代码**:
```python
import akshare as ak

macro_china_nbs_region_df = ak.macro_china_nbs_region(kind="分省季度数据", path="国民经济核算 > 地区生产总值", period="last3", indicator=None, region="河北省")
print(macro_china_nbs_region_df)

macro_china_nbs_region_df = ak.macro_china_nbs_region(kind="分省季度数据", path="人民生活 > 居民人均可支配收入", indicator='居民人均可支配收入_累计值(元)', period="2022")
print(macro_china_nbs_region_df)
```

**标签**: region, 宏观数据, china, nbs, macro

---

#### ak.macro_stock_finance

- **描述**: 同花顺-数据中心-宏观数据-股票筹资
- **数据源**: https://data.10jqka.com.cn/macro/finance/
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `月份` (object): -
- `募集资金` (float64): -
- `首发募集资金` (float64): -
- `增发募集资金` (float64): -
- `配股募集资金` (float64): -

**示例代码**:
```python
import akshare as ak

macro_stock_finance_df = ak.macro_stock_finance()
print(macro_stock_finance_df)
```

**标签**: stock, 宏观, 宏观数据, macro, finance, 股票

---

#### ak.macro_rmb_loan

- **描述**: 同花顺-数据中心-宏观数据-新增人民币贷款
- **数据源**: https://data.10jqka.com.cn/macro/loan/
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `月份` (object): -
- `新增人民币贷款-总额` (float64): -
- `新增人民币贷款-同比` (object): -
- `新增人民币贷款-环比` (object): -
- `累计人民币贷款-总额` (float64): -
- `累计人民币贷款-同比` (object): -

**示例代码**:
```python
import akshare as ak

macro_rmb_loan_df = ak.macro_rmb_loan()
print(macro_rmb_loan_df)
```

**标签**: 宏观, 宏观数据, macro, rmb, loan

---

#### ak.macro_rmb_deposit

- **描述**: 同花顺-数据中心-宏观数据-人民币存款余额
- **数据源**: https://data.10jqka.com.cn/macro/rmb/
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `月份` (object): -
- `新增存款-数量` (float64): -
- `新增存款-同比` (object): -
- `新增存款-环比` (object): -
- `新增企业存款-数量` (float64): -
- `新增企业存款-同比` (object): -
- `新增企业存款-环比` (object): -
- `新增储蓄存款-数量` (float64): -
- `新增储蓄存款-同比` (object): -
- `新增储蓄存款-环比` (object): -
- `新增其他存款-数量` (float64): -
- `新增其他存款-同比` (object): -
- `新增其他存款-环比` (object): -

**示例代码**:
```python
import akshare as ak

macro_rmb_deposit_df = ak.macro_rmb_deposit()
print(macro_rmb_deposit_df)
```

**标签**: deposit, 宏观, 宏观数据, macro, rmb

---

#### ak.macro_china_hk_cpi

- **描述**: 东方财富-经济数据一览-中国香港-消费者物价指数
- **数据源**: https://data.eastmoney.com/cjsj/foreign_8_0.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_china_hk_cpi_df = ak.macro_china_hk_cpi()
print(macro_china_hk_cpi_df)
```

**标签**: 指数, 宏观数据, hk, china, cpi, macro

---

#### ak.macro_china_hk_cpi_ratio

- **描述**: 东方财富-经济数据一览-中国香港-消费者物价指数年率
- **数据源**: https://data.eastmoney.com/cjsj/foreign_8_1.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): 注意单位: %
- `现值` (float64): 注意单位: %
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_china_hk_cpi_ratio_df = ak.macro_china_hk_cpi_ratio()
print(macro_china_hk_cpi_ratio_df)
```

**标签**: ratio, 指数, 宏观数据, hk, china, cpi, macro

---

#### ak.macro_china_hk_rate_of_unemployment

- **描述**: 东方财富-经济数据一览-中国香港-失业率
- **数据源**: https://data.eastmoney.com/cjsj/foreign_8_2.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): 注意单位: %
- `现值` (float64): 注意单位: %
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_china_hk_rate_of_unemployment_df = ak.macro_china_hk_rate_of_unemployment()
print(macro_china_hk_rate_of_unemployment_df)
```

**标签**: 宏观数据, hk, china, macro, unemployment, of, rate

---

#### ak.macro_china_hk_gbp

- **描述**: 东方财富-经济数据一览-中国香港-香港 GDP
- **数据源**: https://data.eastmoney.com/cjsj/foreign_8_3.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): 注意单位: 亿港元
- `现值` (float64): 注意单位: 亿港元
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_china_hk_gbp_df = ak.macro_china_hk_gbp()
print(macro_china_hk_gbp_df)
```

**标签**: 宏观数据, hk, china, macro, gbp

---

#### ak.macro_china_hk_gbp_ratio

- **描述**: 东方财富-经济数据一览-中国香港-香港 GDP 同比
- **数据源**: https://data.eastmoney.com/cjsj/foreign_8_4.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): 注意单位: %
- `现值` (float64): 注意单位: %
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_china_hk_gbp_ratio_df = ak.macro_china_hk_gbp_ratio()
print(macro_china_hk_gbp_ratio_df)
```

**标签**: ratio, 宏观数据, hk, china, macro, gbp

---

#### ak.macro_china_hk_building_volume

- **描述**: 东方财富-经济数据一览-中国香港-香港楼宇买卖合约数量
- **数据源**: https://data.eastmoney.com/cjsj/foreign_8_5.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_china_hk_building_volume_df = ak.macro_china_hk_building_volume()
print(macro_china_hk_building_volume_df)
```

**标签**: building, 宏观数据, hk, china, volume, macro

---

#### ak.macro_china_hk_building_amount

- **描述**: 东方财富-经济数据一览-中国香港-香港楼宇买卖合约成交金额
- **数据源**: https://data.eastmoney.com/cjsj/foreign_8_6.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): 注意单位: 亿港元
- `现值` (float64): 注意单位: 亿港元
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_china_hk_building_amount_df = ak.macro_china_hk_building_amount()
print(macro_china_hk_building_amount_df)
```

**标签**: building, amount, 宏观数据, hk, china, macro

---

#### ak.macro_china_hk_trade_diff_ratio

- **描述**: 东方财富-经济数据一览-中国香港-香港商品贸易差额年率
- **数据源**: https://data.eastmoney.com/cjsj/foreign_8_7.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): 注意单位: %
- `现值` (float64): 注意单位: %
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_china_hk_trade_diff_ratio_df = ak.macro_china_hk_trade_diff_ratio()
print(macro_china_hk_trade_diff_ratio_df)
```

**标签**: ratio, 宏观数据, hk, china, diff, macro, trade

---

#### ak.macro_china_hk_ppi

- **描述**: 东方财富-经济数据一览-中国香港-香港制造业PPI年率
- **数据源**: https://data.eastmoney.com/cjsj/foreign_8_8.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): 注意单位: %
- `现值` (float64): 注意单位: %
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_china_hk_ppi_df = ak.macro_china_hk_ppi()
print(macro_china_hk_ppi_df)
```

**标签**: 宏观数据, ppi, china, hk, macro

---

#### ak.macro_usa_gdp_monthly

- **描述**: 美国国内生产总值(GDP)报告, 数据区间从 20080228-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_gdp
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_usa_gdp_monthly_df = ak.macro_usa_gdp_monthly()
print(macro_usa_gdp_monthly_df)
```

**标签**: usa, monthly, gdp, 宏观数据, macro

---

#### ak.macro_usa_cpi_monthly

- **描述**: 美国 CPI 月率报告, 数据区间从 19700101-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_cpi
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_usa_cpi_monthly_df = ak.macro_usa_cpi_monthly()
print(macro_usa_cpi_monthly_df)
```

**标签**: usa, monthly, 宏观数据, cpi, macro

---

#### ak.macro_usa_cpi_yoy

- **描述**: 东方财富-经济数据一览-美国-CPI年率, 数据区间从2008-至今
- **数据源**: https://data.eastmoney.com/cjsj/foreign_0_12.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `发布日期` (object): -
- `现值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_usa_cpi_yoy_df = ak.macro_usa_cpi_yoy()
print(macro_usa_cpi_yoy_df)
```

**标签**: usa, 宏观数据, cpi, macro, yoy

---

#### ak.macro_usa_core_cpi_monthly

- **描述**: 美国核心 CPI 月率报告, 数据区间从 19700101-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_core_cpi
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_usa_core_cpi_monthly_df = ak.macro_usa_core_cpi_monthly()
print(macro_usa_core_cpi_monthly_df)
```

**标签**: usa, monthly, 宏观数据, cpi, core, macro

---

#### ak.macro_usa_personal_spending

- **描述**: 美国个人支出月率报告, 数据区间从 19700101-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_personal_spending
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_usa_personal_spending_df = ak.macro_usa_personal_spending()
print(macro_usa_personal_spending_df)
```

**标签**: usa, spending, 宏观数据, macro, personal

---

#### ak.macro_usa_retail_sales

- **描述**: 美国零售销售月率报告, 数据区间从 19920301-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_retail_sales
- **使用限制**: 单次返回所有历史数据

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_usa_retail_sales_df = ak.macro_usa_retail_sales()
print(macro_usa_retail_sales_df)
```

**标签**: usa, sales, 宏观数据, retail, macro

---

#### ak.macro_usa_import_price

- **描述**: 美国进口物价指数报告, 数据区间从 19890201-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_import_price
- **使用限制**: 单次返回所有历史数据

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_usa_import_price_df = ak.macro_usa_import_price()
print(macro_usa_import_price_df)
```

**标签**: usa, import, 指数, 宏观数据, macro, price

---

#### ak.macro_usa_export_price

- **描述**: 美国出口价格指数报告, 数据区间从 19890201-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_export_price
- **使用限制**: 单次返回所有历史数据

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_usa_export_price_df = ak.macro_usa_export_price()
print(macro_usa_export_price_df)
```

**标签**: usa, export, 指数, 宏观数据, macro, price

---

#### ak.macro_usa_lmci

- **描述**: 美联储劳动力市场状况指数报告, 数据区间从 20141006-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_lmci
- **使用限制**: 单次返回所有历史数据

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_usa_lmci_df = ak.macro_usa_lmci()
print(macro_usa_lmci_df)
```

**标签**: usa, lmci, 指数, 宏观数据, macro

---

#### ak.macro_usa_unemployment_rate

- **描述**: 美国失业率报告, 数据区间从 19700101-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_unemployment_rate
- **使用限制**: 单次返回所有历史数据

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_usa_unemployment_rate_df = ak.macro_usa_unemployment_rate()
print(macro_usa_unemployment_rate_df)
```

**标签**: usa, 宏观数据, macro, unemployment, rate

---

#### ak.macro_usa_job_cuts

- **描述**: 美国挑战者企业裁员人数报告, 数据区间从 19940201-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_job_cuts
- **使用限制**: 单次返回所有历史数据

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: 万人
- `预测值` (float64): 注意单位: 万人
- `前值` (float64): 注意单位: 万人

**示例代码**:
```python
import akshare as ak

macro_usa_job_cuts_df = ak.macro_usa_job_cuts()
print(macro_usa_job_cuts_df)
```

**标签**: usa, 宏观数据, cuts, macro, job

---

#### ak.macro_usa_non_farm

- **描述**: 美国非农就业人数报告, 数据区间从 19700102-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_nonfarm_payrolls
- **使用限制**: 单次返回所有历史数据

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: 万人
- `预测值` (float64): 注意单位: 万人
- `前值` (float64): 注意单位: 万人

**示例代码**:
```python
import akshare as ak

macro_usa_non_farm_df = ak.macro_usa_non_farm()
print(macro_usa_non_farm_df)
```

**标签**: usa, farm, 宏观数据, macro, non

---

#### ak.macro_usa_adp_employment

- **描述**: 美国 ADP 就业人数报告, 数据区间从 20010601-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_adp_nonfarm_employment
- **使用限制**: 单次返回所有历史数据

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: 万人
- `预测值` (float64): 注意单位: 万人
- `前值` (float64): 注意单位: 万人

**示例代码**:
```python
import akshare as ak

macro_usa_adp_employment_df = ak.macro_usa_adp_employment()
print(macro_usa_adp_employment_df)
```

**标签**: usa, adp, 宏观数据, macro, employment

---

#### ak.macro_usa_core_pce_price

- **描述**: 美国核心 PCE 物价指数年率报告, 数据区间从 19700101-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_core_pce_price
- **使用限制**: 单次返回所有历史数据

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_usa_core_pce_price_df = ak.macro_usa_core_pce_price()
print(macro_usa_core_pce_price_df)
```

**标签**: usa, 指数, 宏观数据, macro, core, price, pce

---

#### ak.macro_usa_real_consumer_spending

- **描述**: 美国实际个人消费支出季率初值报告, 数据区间从 20131107-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_real_consumer_spending
- **使用限制**: 单次返回所有历史数据

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_usa_real_consumer_spending_df = ak.macro_usa_real_consumer_spending()
print(macro_usa_real_consumer_spending_df)
```

**标签**: usa, spending, real, 宏观数据, macro, consumer

---

#### ak.macro_usa_trade_balance

- **描述**: 美国贸易帐报告, 数据区间从 19700101-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_trade_balance
- **使用限制**: 单次返回所有历史数据

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: 亿美元
- `预测值` (float64): 注意单位: 亿美元
- `前值` (float64): 注意单位: 亿美元

**示例代码**:
```python
import akshare as ak

macro_usa_trade_balance_df = ak.macro_usa_trade_balance()
print(macro_usa_trade_balance_df)
```

**标签**: usa, balance, 宏观数据, macro, trade

---

#### ak.macro_usa_current_account

- **描述**: 美国经常帐报告, 数据区间从 20080317-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_current_account
- **使用限制**: 单次返回所有历史数据

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: 亿美元
- `预测值` (float64): 注意单位: 亿美元
- `前值` (float64): 注意单位: 亿美元

**示例代码**:
```python
import akshare as ak

macro_usa_current_account_df = ak.macro_usa_current_account()
print(macro_usa_current_account_df)
```

**标签**: usa, account, 宏观数据, current, macro

---

#### ak.macro_usa_rig_count

- **描述**: 贝克休斯钻井报告, 数据区间从 19870717-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_rig_count_summary
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `钻井总数_钻井数` (float64): -
- `钻井总数_变化` (float64): -
- `美国石油钻井_钻井数` (float64): -
- `美国石油钻井_变化` (float64): -
- `混合钻井_钻井数` (float64): -
- `混合钻井_变化` (float64): -
- `美国天然气钻井_钻井数` (float64): -
- `美国天然气钻井_变化` (float64): -

**示例代码**:
```python
import akshare as ak

macro_usa_rig_count_df = ak.macro_usa_rig_count()
print(macro_usa_rig_count_df)
```

**标签**: usa, rig, count, 宏观数据, macro

---

#### ak.macro_usa_ppi

- **描述**: 美国生产者物价指数(PPI)报告, 数据区间从 20080226-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_ppi
- **使用限制**: 单次返回所有历史数据

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_usa_ppi_df = ak.macro_usa_ppi()
print(macro_usa_ppi_df)
```

**标签**: usa, 指数, 宏观数据, ppi, macro

---

#### ak.macro_usa_core_ppi

- **描述**: 美国核心生产者物价指数(PPI)报告, 数据区间从 20080318-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_core_ppi
- **使用限制**: 单次返回所有历史数据

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_usa_core_ppi_df = ak.macro_usa_core_ppi()
print(macro_usa_core_ppi_df)
```

**标签**: usa, 指数, 宏观数据, ppi, macro, core

---

#### ak.macro_usa_api_crude_stock

- **描述**: 美国 API 原油库存报告, 数据区间从 20120328-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_api_crude_stock
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: 万桶
- `预测值` (float64): 注意单位: 万桶
- `前值` (float64): 注意单位: 万桶

**示例代码**:
```python
import akshare as ak

macro_usa_api_crude_stock_df = ak.macro_usa_api_crude_stock()
print(macro_usa_api_crude_stock_df)
```

**标签**: usa, api, stock, 宏观数据, macro, crude

---

#### ak.macro_usa_pmi

- **描述**: 美国 Markit 制造业 PMI 初值报告, 数据区间从 20120601-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_pmi
- **使用限制**: 单次返回所有历史数据

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): -
- `预测值` (float64): -
- `前值` (float64): -

**示例代码**:
```python
import akshare as ak

macro_usa_pmi_df = ak.macro_usa_pmi()
print(macro_usa_pmi_df)
```

**标签**: usa, pmi, macro, 宏观数据

---

#### ak.macro_usa_ism_pmi

- **描述**: 美国 ISM 制造业 PMI 报告, 数据区间从 19700101-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_ism_pmi
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): -
- `预测值` (float64): -
- `前值` (float64): -

**示例代码**:
```python
import akshare as ak

macro_usa_ism_pmi_df = ak.macro_usa_ism_pmi()
print(macro_usa_ism_pmi_df)
```

**标签**: ism, usa, pmi, 宏观数据, macro

---

#### ak.macro_usa_industrial_production

- **描述**: 美国工业产出月率报告, 数据区间从 19700101-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_industrial_production
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_usa_industrial_production_df = ak.macro_usa_industrial_production()
print(macro_usa_industrial_production_df)
```

**标签**: usa, 宏观数据, production, macro, industrial

---

#### ak.macro_usa_durable_goods_orders

- **描述**: 美国耐用品订单月率报告, 数据区间从 20080227-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_durable_goods_orders
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_usa_durable_goods_orders_df = ak.macro_usa_durable_goods_orders()
print(macro_usa_durable_goods_orders_df)
```

**标签**: usa, orders, 宏观数据, goods, durable, macro

---

#### ak.macro_usa_factory_orders

- **描述**: 美国工厂订单月率报告, 数据区间从 19920401-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_factory_orders
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_usa_factory_orders_df = ak.macro_usa_factory_orders()
print(macro_usa_factory_orders_df)
```

**标签**: usa, factory, orders, 宏观数据, macro

---

#### ak.macro_usa_services_pmi

- **描述**: 美国Markit服务业PMI初值报告, 数据区间从 20120701-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_services_pmi
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): -
- `预测值` (float64): -
- `前值` (float64): -

**示例代码**:
```python
import akshare as ak

macro_usa_services_pmi_df = ak.macro_usa_services_pmi()
print(macro_usa_services_pmi_df)
```

**标签**: usa, pmi, 宏观数据, services, macro

---

#### ak.macro_usa_business_inventories

- **描述**: 美国商业库存月率报告, 数据区间从 19920301-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_business_inventories
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_usa_business_inventories_df = ak.macro_usa_business_inventories()
print(macro_usa_business_inventories_df)
```

**标签**: usa, inventories, 宏观数据, macro, business

---

#### ak.macro_usa_ism_non_pmi

- **描述**: 美国 ISM 非制造业 PMI 报告, 数据区间从 19970801-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_ism_non_pmi
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): -
- `预测值` (float64): -
- `前值` (float64): -

**示例代码**:
```python
import akshare as ak

macro_usa_ism_non_pmi_df = ak.macro_usa_ism_non_pmi()
print(macro_usa_ism_non_pmi_df)
```

**标签**: ism, usa, pmi, 宏观数据, macro, non

---

#### ak.macro_usa_nahb_house_market_index

- **描述**: 美国 NAHB 房产市场指数报告, 数据区间从 19850201-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_nahb_house_market_index
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): -
- `预测值` (float64): -
- `前值` (float64): -

**示例代码**:
```python
import akshare as ak

macro_usa_nahb_house_market_index_df = ak.macro_usa_nahb_house_market_index()
print(macro_usa_nahb_house_market_index_df)
```

**标签**: nahb, usa, house, index, 指数, 宏观数据, macro, market

---

#### ak.macro_usa_house_starts

- **描述**: 美国新屋开工总数年化报告, 数据区间从 19700101-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_house_starts
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: 万户
- `预测值` (float64): 注意单位: 万户
- `前值` (float64): 注意单位: 万户

**示例代码**:
```python
import akshare as ak

macro_usa_house_starts_df = ak.macro_usa_house_starts()
print(macro_usa_house_starts_df)
```

**标签**: usa, house, starts, 宏观数据, macro

---

#### ak.macro_usa_new_home_sales

- **描述**: 美国新屋销售总数年化报告, 数据区间从 19700101-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_new_home_sales
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: 万户
- `预测值` (float64): 注意单位: 万户
- `前值` (float64): 注意单位: 万户

**示例代码**:
```python
import akshare as ak

macro_usa_new_home_sales_df = ak.macro_usa_new_home_sales()
print(macro_usa_new_home_sales_df)
```

**标签**: usa, sales, home, 宏观数据, macro, new

---

#### ak.macro_usa_building_permits

- **描述**: 美国营建许可总数报告, 数据区间从 20080220-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_building_permits
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: 万户
- `预测值` (float64): 注意单位: 万户
- `前值` (float64): 注意单位: 万户

**示例代码**:
```python
import akshare as ak

macro_usa_building_permits_df = ak.macro_usa_building_permits()
print(macro_usa_building_permits_df)
```

**标签**: usa, building, permits, 宏观数据, macro

---

#### ak.macro_usa_exist_home_sales

- **描述**: 美国成屋销售总数年化报告, 数据区间从 19700101-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_exist_home_sales
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: 万户
- `预测值` (float64): 注意单位: 万户
- `前值` (float64): 注意单位: 万户

**示例代码**:
```python
import akshare as ak

macro_usa_exist_home_sales_df = ak.macro_usa_exist_home_sales()
print(macro_usa_exist_home_sales_df)
```

**标签**: usa, sales, home, 宏观数据, macro, exist

---

#### ak.macro_usa_house_price_index

- **描述**: 美国 FHFA 房价指数月率报告, 数据区间从 19910301-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_house_price_index
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_usa_house_price_index_df = ak.macro_usa_house_price_index()
print(macro_usa_house_price_index_df)
```

**标签**: usa, house, index, 指数, 宏观数据, macro, price

---

#### ak.macro_usa_spcs20

- **描述**: 美国S&P/CS20座大城市房价指数年率报告, 数据区间从 20010201-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_spcs20
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_usa_spcs20_df = ak.macro_usa_spcs20()
print(macro_usa_spcs20_df)
```

**标签**: usa, 指数, 宏观数据, macro, spcs20

---

#### ak.macro_usa_pending_home_sales

- **描述**: 美国成屋签约销售指数月率报告, 数据区间从 20010301-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_usa_pending_home_sales
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_usa_pending_home_sales_df = ak.macro_usa_pending_home_sales()
print(macro_usa_pending_home_sales_df)
```

**标签**: usa, sales, home, 指数, 宏观数据, macro, pending

---

#### ak.macro_usa_phs

- **描述**: 东方财富-经济数据一览-美国-未决房屋销售月率, 数据区间从 20080201-至今
- **数据源**: http://data.eastmoney.com/cjsj/foreign_0_5.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): 注意单位: %
- `现值` (float64): 注意单位: %
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_usa_phs_df = ak.macro_usa_phs()
print(macro_usa_phs_df)
```

**标签**: phs, usa, macro, 宏观数据

---

#### ak.macro_usa_cb_consumer_confidence

- **描述**: 美国谘商会消费者信心指数报告, 数据区间从 19700101-至今
- **数据源**: https://cdn.jin10.com/dc/reports/dc_usa_cb_consumer_confidence_all.js?v=1578576859
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): -
- `预测值` (float64): -
- `前值` (float64): -

**示例代码**:
```python
import akshare as ak

macro_usa_cb_consumer_confidence_df = ak.macro_usa_cb_consumer_confidence()
print(macro_usa_cb_consumer_confidence_df)
```

**标签**: usa, 指数, 宏观数据, macro, cb, consumer, confidence

---

#### ak.macro_usa_nfib_small_business

- **描述**: 美国NFIB小型企业信心指数报告, 数据区间从 19750201-至今
- **数据源**: https://cdn.jin10.com/dc/reports/dc_usa_nfib_small_business_all.js?v=1578576631
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): -
- `预测值` (float64): -
- `前值` (float64): -

**示例代码**:
```python
import akshare as ak

macro_usa_nfib_small_business_df = ak.macro_usa_nfib_small_business()
print(macro_usa_nfib_small_business_df)
```

**标签**: usa, small, 指数, 宏观数据, macro, nfib, business

---

#### ak.macro_usa_michigan_consumer_sentiment

- **描述**: 美国密歇根大学消费者信心指数初值报告, 数据区间从 19700301-至今
- **数据源**: https://cdn.jin10.com/dc/reports/dc_usa_michigan_consumer_sentiment_all.js?v=1578576228
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): -
- `预测值` (float64): -
- `前值` (float64): -

**示例代码**:
```python
import akshare as ak

macro_usa_michigan_consumer_sentiment_df = ak.macro_usa_michigan_consumer_sentiment()
print(macro_usa_michigan_consumer_sentiment_df)
```

**标签**: usa, 指数, michigan, 宏观数据, macro, consumer, sentiment

---

#### ak.macro_usa_eia_crude_rate

- **描述**: 美国EIA原油库存报告, 数据区间从 19950801-至今
- **数据源**: https://cdn.jin10.com/dc/reports/dc_usa_michigan_consumer_sentiment_all.js?v=1578576228
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: 万桶
- `预测值` (float64): 注意单位: 万桶
- `前值` (float64): 注意单位: 万桶

**示例代码**:
```python
import akshare as ak

macro_usa_eia_crude_rate_df = ak.macro_usa_eia_crude_rate()
print(macro_usa_eia_crude_rate_df)
```

**标签**: usa, 宏观数据, macro, crude, eia, rate

---

#### ak.macro_usa_initial_jobless

- **描述**: 美国初请失业金人数报告, 数据区间从 19700101-至今
- **数据源**: https://cdn.jin10.com/dc/reports/dc_usa_michigan_consumer_sentiment_all.js?v=1578576228
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: 万人
- `预测值` (float64): 注意单位: 万人
- `前值` (float64): 注意单位: 万人

**示例代码**:
```python
import akshare as ak

macro_usa_initial_jobless_df = ak.macro_usa_initial_jobless()
print(macro_usa_initial_jobless_df)
```

**标签**: usa, initial, jobless, 宏观数据, macro

---

#### ak.macro_usa_crude_inner

- **描述**: 美国原油产量报告, 数据区间从 19830107-至今, 每周三公布(美国节假日除外), 美国能源信息署(EIA)
- **数据源**: https://datacenter.jin10.com/reportType/dc_eia_crude_oil_produce
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `美国国内原油总量-产量` (float64): -
- `美国国内原油总量-变化` (float64): -
- `美国本土48州原油产量-产量` (float64): -
- `美国本土48州原油产量-变化` (float64): -
- `美国阿拉斯加州原油产量-产量` (float64): -
- `美国阿拉斯加州原油产量-变化` (float64): -

**示例代码**:
```python
import akshare as ak

macro_usa_crude_inner_df = ak.macro_usa_crude_inner()
print(macro_usa_crude_inner_df)
```

**标签**: usa, 宏观数据, macro, crude, inner

---

#### ak.macro_euro_gdp_yoy

- **描述**: 欧元区季度 GDP 年率报告, 数据区间从 20131114-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_eurozone_gdp_yoy
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_euro_gdp_yoy_df = ak.macro_euro_gdp_yoy()
print(macro_euro_gdp_yoy_df)
```

**标签**: gdp, euro, 宏观数据, macro, yoy

---

#### ak.macro_euro_cpi_mom

- **描述**: 欧元区 CPI 月率报告, 数据区间从 19900301-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_eurozone_cpi_mom
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_euro_cpi_mom_df = ak.macro_euro_cpi_mom()
print(macro_euro_cpi_mom_df)
```

**标签**: euro, 宏观数据, cpi, macro, mom

---

#### ak.macro_euro_cpi_yoy

- **描述**: 欧元区 CPI 年率报告, 数据区间从 19910201-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_eurozone_cpi_yoy
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_euro_cpi_yoy_df = ak.macro_euro_cpi_yoy()
print(macro_euro_cpi_yoy_df)
```

**标签**: euro, 宏观数据, cpi, macro, yoy

---

#### ak.macro_euro_ppi_mom

- **描述**: 欧元区 PPI 月率报告, 数据区间从 19810301-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_eurozone_ppi_mom
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_euro_ppi_mom_df = ak.macro_euro_ppi_mom()
print(macro_euro_ppi_mom_df)
```

**标签**: euro, 宏观数据, ppi, macro, mom

---

#### ak.macro_euro_retail_sales_mom

- **描述**: 欧元区零售销售月率报告, 数据区间从 20000301-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_eurozone_retail_sales_mom
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_euro_retail_sales_mom_df = ak.macro_euro_retail_sales_mom()
print(macro_euro_retail_sales_mom_df)
```

**标签**: sales, euro, 宏观数据, retail, macro, mom

---

#### ak.macro_euro_employment_change_qoq

- **描述**: 欧元区季调后就业人数季率报告, 数据区间从 20083017-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_eurozone_employment_change_qoq
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_euro_employment_change_qoq_df = ak.macro_euro_employment_change_qoq()
print(macro_euro_employment_change_qoq_df)
```

**标签**: qoq, change, euro, 宏观数据, macro, employment

---

#### ak.macro_euro_unemployment_rate_mom

- **描述**: 欧元区失业率报告, 数据区间从 19980501-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_eurozone_unemployment_rate_mom
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_euro_unemployment_rate_mom_df = ak.macro_euro_unemployment_rate_mom()
print(macro_euro_unemployment_rate_mom_df)
```

**标签**: euro, 宏观数据, macro, mom, unemployment, rate

---

#### ak.macro_euro_trade_balance

- **描述**: 欧元区未季调贸易帐报告, 数据区间从 19990201-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_eurozone_trade_balance_mom
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_euro_trade_balance_df = ak.macro_euro_trade_balance()
print(macro_euro_trade_balance_df)
```

**标签**: balance, euro, 宏观数据, macro, trade

---

#### ak.macro_euro_current_account_mom

- **描述**: 欧元区经常帐报告, 数据区间从 20080221-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_eurozone_current_account_mom
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_euro_current_account_mom_df = ak.macro_euro_current_account_mom()
print(macro_euro_current_account_mom_df)
```

**标签**: account, euro, 宏观数据, current, macro, mom

---

#### ak.macro_euro_industrial_production_mom

- **描述**: 欧元区工业产出月率报告, 数据区间从 19910301-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_eurozone_industrial_production_mom
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_euro_industrial_production_mom_df = ak.macro_euro_industrial_production_mom()
print(macro_euro_industrial_production_mom_df)
```

**标签**: euro, 宏观数据, production, macro, mom, industrial

---

#### ak.macro_euro_manufacturing_pmi

- **描述**: 欧元区制造业 PMI 初值报告, 数据区间从 20080222-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_eurozone_manufacturing_pmi
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_euro_manufacturing_pmi_df = ak.macro_euro_manufacturing_pmi()
print(macro_euro_manufacturing_pmi_df)
```

**标签**: pmi, euro, 宏观数据, manufacturing, macro

---

#### ak.macro_euro_services_pmi

- **描述**: 欧元区服务业 PMI 终值报告, 数据区间从 20080222-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_eurozone_services_pmi
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_euro_services_pmi_df = ak.macro_euro_services_pmi()
print(macro_euro_services_pmi_df)
```

**标签**: pmi, euro, 宏观数据, services, macro

---

#### ak.macro_euro_zew_economic_sentiment

- **描述**: 欧元区 ZEW 经济景气指数报告, 数据区间从 20080212-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_eurozone_zew_economic_sentiment
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_euro_zew_economic_sentiment_df = ak.macro_euro_zew_economic_sentiment()
print(macro_euro_zew_economic_sentiment_df)
```

**标签**: economic, zew, 指数, euro, 宏观数据, macro, sentiment

---

#### ak.macro_euro_sentix_investor_confidence

- **描述**: 欧元区 Sentix 投资者信心指数报告, 数据区间从 20020801-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_eurozone_sentix_investor_confidence
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `今值` (float64): 注意单位: %
- `预测值` (float64): 注意单位: %
- `前值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

macro_euro_sentix_investor_confidence_df = ak.macro_euro_sentix_investor_confidence()
print(macro_euro_sentix_investor_confidence_df)
```

**标签**: investor, sentix, 指数, euro, 宏观数据, macro, confidence

---

#### ak.macro_germany_ifo

- **描述**: 东方财富-数据中心-经济数据一览-IFO商业景气指数
- **数据源**: https://data.eastmoney.com/cjsj/foreign_1_0.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_germany_ifo_df = ak.macro_germany_ifo()
print(macro_germany_ifo_df)
```

**标签**: 指数, 宏观数据, germany, ifo, macro

---

#### ak.macro_germany_cpi_monthly

- **描述**: 东方财富-数据中心-经济数据一览-德国-消费者物价指数月率终值
- **数据源**: https://data.eastmoney.com/cjsj/foreign_1_1.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_germany_cpi_monthly_df = ak.macro_germany_cpi_monthly()
print(macro_germany_cpi_monthly_df)
```

**标签**: monthly, 指数, 宏观数据, germany, cpi, macro

---

#### ak.macro_germany_cpi_yearly

- **描述**: 东方财富-数据中心-经济数据一览-德国-消费者物价指数年率终值
- **数据源**: https://data.eastmoney.com/cjsj/foreign_1_2.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_germany_cpi_yearly_df = ak.macro_germany_cpi_yearly()
print(macro_germany_cpi_yearly_df)
```

**标签**: 指数, 宏观数据, germany, cpi, macro, yearly

---

#### ak.macro_germany_trade_adjusted

- **描述**: 东方财富-数据中心-经济数据一览-德国-贸易帐(季调后)
- **数据源**: https://data.eastmoney.com/cjsj/foreign_1_3.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_germany_trade_adjusted_df = ak.macro_germany_trade_adjusted()
print(macro_germany_trade_adjusted_df)
```

**标签**: 宏观数据, germany, macro, trade, adjusted

---

#### ak.macro_germany_gdp

- **描述**: 东方财富-数据中心-经济数据一览-德国-GDP
- **数据源**: https://data.eastmoney.com/cjsj/foreign_1_4.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_germany_gdp_df = ak.macro_germany_gdp()
print(macro_germany_gdp_df)
```

**标签**: gdp, germany, macro, 宏观数据

---

#### ak.macro_germany_retail_sale_monthly

- **描述**: 东方财富-数据中心-经济数据一览-德国-实际零售销售月率
- **数据源**: https://data.eastmoney.com/cjsj/foreign_1_5.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_germany_retail_sale_monthly_df = ak.macro_germany_retail_sale_monthly()
print(macro_germany_retail_sale_monthly_df)
```

**标签**: monthly, sale, 宏观数据, retail, germany, macro

---

#### ak.macro_germany_retail_sale_yearly

- **描述**: 东方财富-数据中心-经济数据一览-德国-实际零售销售年率
- **数据源**: https://data.eastmoney.com/cjsj/foreign_1_6.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_germany_retail_sale_yearly_df = ak.macro_germany_retail_sale_yearly()
print(macro_germany_retail_sale_yearly_df)
```

**标签**: sale, 宏观数据, retail, germany, macro, yearly

---

#### ak.macro_germany_zew

- **描述**: 东方财富-数据中心-经济数据一览-德国-ZEW 经济景气指数
- **数据源**: https://data.eastmoney.com/cjsj/foreign_1_7.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_germany_zew_df = ak.macro_germany_zew()
print(macro_germany_zew_df)
```

**标签**: zew, 指数, 宏观数据, germany, macro

---

#### ak.macro_swiss_svme

- **描述**: 东方财富-经济数据-瑞士-SVME采购经理人指数
- **数据源**: http://data.eastmoney.com/cjsj/foreign_2_0.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_swiss_svme_df = ak.macro_swiss_svme()
print(macro_swiss_svme_df)
```

**标签**: 指数, 宏观数据, macro, swiss, svme

---

#### ak.macro_swiss_trade

- **描述**: 东方财富-经济数据-瑞士-贸易帐
- **数据源**: http://data.eastmoney.com/cjsj/foreign_2_1.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_swiss_trade_df = ak.macro_swiss_trade()
print(macro_swiss_trade_df)
```

**标签**: swiss, macro, 宏观数据, trade

---

#### ak.macro_swiss_cpi_yearly

- **描述**: 东方财富-经济数据-瑞士-消费者物价指数年率
- **数据源**: http://data.eastmoney.com/cjsj/foreign_2_2.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_swiss_cpi_yearly_df = ak.macro_swiss_cpi_yearly()
print(macro_swiss_cpi_yearly_df)
```

**标签**: 指数, 宏观数据, macro, cpi, yearly, swiss

---

#### ak.macro_swiss_gdp_quarterly

- **描述**: 东方财富-经济数据-瑞士-GDP 季率
- **数据源**: http://data.eastmoney.com/cjsj/foreign_2_3.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_swiss_gdp_quarterly_df = ak.macro_swiss_gdp_quarterly()
print(macro_swiss_gdp_quarterly_df)
```

**标签**: gdp, 宏观数据, macro, quarterly, swiss

---

#### ak.macro_swiss_gbd_yearly

- **描述**: 东方财富-经济数据-瑞士-GDP 年率
- **数据源**: http://data.eastmoney.com/cjsj/foreign_2_4.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_swiss_gbd_yearly_df = ak.macro_swiss_gbd_yearly()
print(macro_swiss_gbd_yearly_df)
```

**标签**: 宏观数据, gbd, macro, yearly, swiss

---

#### ak.macro_swiss_gbd_bank_rate

- **描述**: 东方财富-经济数据-瑞士-央行公布利率决议
- **数据源**: http://data.eastmoney.com/cjsj/foreign_2_5.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_swiss_gbd_bank_rate_df = ak.macro_swiss_gbd_bank_rate()
print(macro_swiss_gbd_bank_rate_df)
```

**标签**: bank, 宏观数据, gbd, macro, swiss, rate

---

#### ak.macro_japan_bank_rate

- **描述**: 东方财富-经济数据-日本-央行公布利率决议
- **数据源**: http://data.eastmoney.com/cjsj/foreign_3_0.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_japan_bank_rate_df = ak.macro_japan_bank_rate()
print(macro_japan_bank_rate_df)
```

**标签**: japan, bank, 宏观数据, macro, rate

---

#### ak.macro_japan_cpi_yearly

- **描述**: 东方财富-经济数据-日本-全国消费者物价指数年率
- **数据源**: http://data.eastmoney.com/cjsj/foreign_3_1.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_japan_cpi_yearly_df = ak.macro_japan_cpi_yearly()
print(macro_japan_cpi_yearly_df)
```

**标签**: japan, 指数, 宏观数据, cpi, macro, yearly

---

#### ak.macro_japan_core_cpi_yearly

- **描述**: 东方财富-经济数据-日本-全国核心消费者物价指数年率
- **数据源**: http://data.eastmoney.com/cjsj/foreign_2_2.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_japan_core_cpi_yearly_df = ak.macro_japan_core_cpi_yearly()
print(macro_japan_core_cpi_yearly_df)
```

**标签**: japan, 指数, 宏观数据, cpi, core, macro, yearly

---

#### ak.macro_japan_unemployment_rate

- **描述**: 东方财富-经济数据-日本-失业率
- **数据源**: http://data.eastmoney.com/cjsj/foreign_2_3.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_japan_unemployment_rate_df = ak.macro_japan_unemployment_rate()
print(macro_japan_unemployment_rate_df)
```

**标签**: japan, 宏观数据, macro, unemployment, rate

---

#### ak.macro_japan_head_indicator

- **描述**: 东方财富-经济数据-日本-领先指标终值
- **数据源**: http://data.eastmoney.com/cjsj/foreign_3_4.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_japan_head_indicator_df = ak.macro_japan_head_indicator()
print(macro_japan_head_indicator_df)
```

**标签**: indicator, japan, 宏观数据, head, macro

---

#### ak.macro_uk_halifax_monthly

- **描述**: 东方财富-经济数据-英国-Halifax 房价指数月率
- **数据源**: http://data.eastmoney.com/cjsj/foreign_4_0.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_uk_halifax_monthly_df = ak.macro_uk_halifax_monthly()
print(macro_uk_halifax_monthly_df)
```

**标签**: monthly, uk, 指数, halifax, 宏观数据, macro

---

#### ak.macro_uk_halifax_yearly

- **描述**: 东方财富-经济数据-英国-Halifax 房价指数年率
- **数据源**: http://data.eastmoney.com/cjsj/foreign_4_1.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_uk_halifax_yearly_df = ak.macro_uk_halifax_yearly()
print(macro_uk_halifax_yearly_df)
```

**标签**: uk, 指数, halifax, 宏观数据, macro, yearly

---

#### ak.macro_uk_trade

- **描述**: 东方财富-经济数据-英国-贸易帐
- **数据源**: http://data.eastmoney.com/cjsj/foreign_4_2.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_uk_trade_df = ak.macro_uk_trade()
print(macro_uk_trade_df)
```

**标签**: uk, macro, 宏观数据, trade

---

#### ak.macro_uk_bank_rate

- **描述**: 东方财富-经济数据-英国-央行公布利率决议
- **数据源**: http://data.eastmoney.com/cjsj/foreign_4_3.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_uk_bank_rate_df = ak.macro_uk_bank_rate()
print(macro_uk_bank_rate_df)
```

**标签**: uk, bank, 宏观数据, macro, rate

---

#### ak.macro_uk_core_cpi_yearly

- **描述**: 东方财富-经济数据-英国-核心消费者物价指数年率
- **数据源**: http://data.eastmoney.com/cjsj/foreign_4_4.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_uk_core_cpi_yearly_df = ak.macro_uk_core_cpi_yearly()
print(macro_uk_core_cpi_yearly_df)
```

**标签**: uk, 指数, 宏观数据, cpi, core, macro, yearly

---

#### ak.macro_uk_core_cpi_monthly

- **描述**: 东方财富-经济数据-英国-核心消费者物价指数月率
- **数据源**: http://data.eastmoney.com/cjsj/foreign_4_7.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_uk_cpi_monthly_df = ak.macro_uk_cpi_monthly()
print(macro_uk_cpi_monthly_df)
```

**标签**: monthly, uk, 指数, 宏观数据, cpi, core, macro

---

#### ak.macro_uk_cpi_yearly

- **描述**: 东方财富-经济数据-英国-消费者物价指数年率
- **数据源**: http://data.eastmoney.com/cjsj/foreign_4_6.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_uk_cpi_yearly_df = ak.macro_uk_cpi_yearly()
print(macro_uk_cpi_yearly_df)
```

**标签**: uk, 指数, 宏观数据, cpi, macro, yearly

---

#### ak.macro_uk_cpi_monthly

- **描述**: 东方财富-经济数据-英国-消费者物价指数月率
- **数据源**: http://data.eastmoney.com/cjsj/foreign_4_7.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_uk_cpi_monthly_df = ak.macro_uk_cpi_monthly()
print(macro_uk_cpi_monthly_df)
```

**标签**: monthly, uk, 指数, 宏观数据, cpi, macro

---

#### ak.macro_uk_retail_monthly

- **描述**: 东方财富-经济数据-英国-零售销售月率
- **数据源**: http://data.eastmoney.com/cjsj/foreign_4_8.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_uk_retail_monthly_df = ak.macro_uk_retail_monthly()
print(macro_uk_retail_monthly_df)
```

**标签**: monthly, uk, 宏观数据, retail, macro

---

#### ak.macro_uk_retail_yearly

- **描述**: 东方财富-经济数据-英国-零售销售年率
- **数据源**: http://data.eastmoney.com/cjsj/foreign_4_9.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_uk_retail_yearly_df = ak.macro_uk_retail_yearly()
print(macro_uk_retail_yearly_df)
```

**标签**: uk, 宏观数据, retail, macro, yearly

---

#### ak.macro_uk_rightmove_yearly

- **描述**: 东方财富-经济数据-英国-Rightmove 房价指数年率
- **数据源**: http://data.eastmoney.com/cjsj/foreign_4_10.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_uk_rightmove_yearly_df = ak.macro_uk_rightmove_yearly()
print(macro_uk_rightmove_yearly_df)
```

**标签**: uk, 指数, rightmove, 宏观数据, macro, yearly

---

#### ak.macro_uk_rightmove_monthly

- **描述**: 东方财富-经济数据-英国-Rightmove 房价指数月率
- **数据源**: http://data.eastmoney.com/cjsj/foreign_4_11.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_uk_rightmove_monthly_df = ak.macro_uk_rightmove_monthly()
print(macro_uk_rightmove_monthly_df)
```

**标签**: monthly, uk, 指数, rightmove, 宏观数据, macro

---

#### ak.macro_uk_gdp_quarterly

- **描述**: 东方财富-经济数据-英国-GDP 季率初值
- **数据源**: http://data.eastmoney.com/cjsj/foreign_4_12.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_uk_gdp_quarterly_df = ak.macro_uk_gdp_quarterly()
print(macro_uk_gdp_quarterly_df)
```

**标签**: gdp, uk, 宏观数据, macro, quarterly

---

#### ak.macro_uk_gdp_yearly

- **描述**: 东方财富-经济数据-英国-GDP 年率初值
- **数据源**: http://data.eastmoney.com/cjsj/foreign_4_13.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_uk_gdp_yearly_df = ak.macro_uk_gdp_yearly()
print(macro_uk_gdp_yearly_df)
```

**标签**: gdp, uk, 宏观数据, macro, yearly

---

#### ak.macro_uk_unemployment_rate

- **描述**: 东方财富-经济数据-英国-失业率
- **数据源**: http://data.eastmoney.com/cjsj/foreign_4_14.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): -
- `现值` (float64): -
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_uk_unemployment_rate_df = ak.macro_uk_unemployment_rate()
print(macro_uk_unemployment_rate_df)
```

**标签**: uk, 宏观数据, macro, unemployment, rate

---

#### ak.macro_australia_retail_rate_monthly

- **描述**: 东方财富-经济数据-澳大利亚-零售销售月率
- **数据源**: http://data.eastmoney.com/cjsj/foreign_5_0.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): 注意单位: %
- `现值` (float64): 注意单位: %
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_australia_retail_rate_monthly_df = ak.macro_australia_retail_rate_monthly()
print(macro_australia_retail_rate_monthly_df)
```

**标签**: australia, monthly, 宏观数据, retail, macro, rate

---

#### ak.macro_australia_trade

- **描述**: 东方财富-经济数据-澳大利亚-贸易帐
- **数据源**: http://data.eastmoney.com/cjsj/foreign_5_1.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): 注意单位: 亿澳元
- `现值` (float64): 注意单位: 亿澳元
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_australia_trade_df = ak.macro_australia_trade()
print(macro_australia_trade_df)
```

**标签**: trade, macro, 宏观数据, australia

---

#### ak.macro_australia_unemployment_rate

- **描述**: 东方财富-经济数据-澳大利亚-失业率
- **数据源**: http://data.eastmoney.com/cjsj/foreign_5_2.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): 注意单位: %
- `现值` (float64): 注意单位: %
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_australia_unemployment_rate_df = ak.macro_australia_unemployment_rate()
print(macro_australia_unemployment_rate_df)
```

**标签**: australia, 宏观数据, macro, unemployment, rate

---

#### ak.macro_australia_ppi_quarterly

- **描述**: 东方财富-经济数据-澳大利亚-生产者物价指数季率
- **数据源**: http://data.eastmoney.com/cjsj/foreign_5_3.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): 注意单位: %
- `现值` (float64): 注意单位: %
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_australia_ppi_quarterly_df = ak.macro_australia_ppi_quarterly()
print(macro_australia_ppi_quarterly_df)
```

**标签**: 指数, 宏观数据, ppi, macro, quarterly, australia

---

#### ak.macro_australia_cpi_quarterly

- **描述**: 东方财富-经济数据-澳大利亚-消费者物价指数季率
- **数据源**: http://data.eastmoney.com/cjsj/foreign_5_4.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): 注意单位: %
- `现值` (float64): 注意单位: %
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_australia_cpi_quarterly_df = ak.macro_australia_cpi_quarterly()
print(macro_australia_cpi_quarterly_df)
```

**标签**: 指数, 宏观数据, cpi, macro, quarterly, australia

---

#### ak.macro_australia_cpi_yearly

- **描述**: 东方财富-经济数据-澳大利亚-消费者物价指数年率
- **数据源**: http://data.eastmoney.com/cjsj/foreign_5_5.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): 注意单位: %
- `现值` (float64): 注意单位: %
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_australia_cpi_yearly_df = ak.macro_australia_cpi_yearly()
print(macro_australia_cpi_yearly_df)
```

**标签**: 指数, 宏观数据, cpi, macro, yearly, australia

---

#### ak.macro_australia_bank_rate

- **描述**: 东方财富-经济数据-澳大利亚-央行公布利率决议
- **数据源**: http://data.eastmoney.com/cjsj/foreign_5_6.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): 注意单位: %
- `现值` (float64): 注意单位: %
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_australia_bank_rate_df = ak.macro_australia_bank_rate()
print(macro_australia_bank_rate_df)
```

**标签**: australia, bank, 宏观数据, macro, rate

---

#### ak.macro_canada_new_house_rate

- **描述**: 东方财富-经济数据-加拿大-新屋开工
- **数据源**: http://data.eastmoney.com/cjsj/foreign_7_0.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): 注意单位: 万
- `现值` (float64): 注意单位: 万
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_canada_new_house_rate_df = ak.macro_canada_new_house_rate()
print(macro_canada_new_house_rate_df)
```

**标签**: house, 宏观数据, canada, macro, new, rate

---

#### ak.macro_canada_unemployment_rate

- **描述**: 东方财富-经济数据-加拿大-失业率
- **数据源**: http://data.eastmoney.com/cjsj/foreign_7_1.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): 注意单位: %
- `现值` (float64): 注意单位: %
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_canada_unemployment_rate_df = ak.macro_canada_unemployment_rate()
print(macro_canada_unemployment_rate_df)
```

**标签**: 宏观数据, canada, macro, unemployment, rate

---

#### ak.macro_canada_trade

- **描述**: 东方财富-经济数据-加拿大-贸易帐
- **数据源**: http://data.eastmoney.com/cjsj/foreign_7_2.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): 注意单位: 亿加元
- `现值` (float64): 注意单位: 亿加元
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_canada_trade_df = ak.macro_canada_trade()
print(macro_canada_trade_df)
```

**标签**: canada, macro, 宏观数据, trade

---

#### ak.macro_canada_retail_rate_monthly

- **描述**: 东方财富-经济数据-加拿大-零售销售月率
- **数据源**: http://data.eastmoney.com/cjsj/foreign_7_3.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): 注意单位: %
- `现值` (float64): 注意单位: %
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_canada_retail_rate_monthly_df = ak.macro_canada_retail_rate_monthly()
print(macro_canada_retail_rate_monthly_df)
```

**标签**: monthly, 宏观数据, retail, canada, macro, rate

---

#### ak.macro_canada_bank_rate

- **描述**: 东方财富-经济数据-加拿大-央行公布利率决议
- **数据源**: http://data.eastmoney.com/cjsj/foreign_7_4.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): 注意单位: %
- `现值` (float64): 注意单位: %
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_canada_bank_rate_df = ak.macro_canada_bank_rate()
print(macro_canada_bank_rate_df)
```

**标签**: bank, 宏观数据, canada, macro, rate

---

#### ak.macro_canada_core_cpi_yearly

- **描述**: 东方财富-经济数据-加拿大-核心消费者物价指数年率
- **数据源**: http://data.eastmoney.com/cjsj/foreign_7_5.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): 注意单位: %
- `现值` (float64): 注意单位: %
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_canada_core_cpi_yearly_df = ak.macro_canada_core_cpi_yearly()
print(macro_canada_core_cpi_yearly_df)
```

**标签**: 指数, 宏观数据, canada, cpi, core, macro, yearly

---

#### ak.macro_canada_core_cpi_monthly

- **描述**: 东方财富-经济数据-加拿大-核心消费者物价指数月率
- **数据源**: http://data.eastmoney.com/cjsj/foreign_7_6.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): 注意单位: %
- `现值` (float64): 注意单位: %
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_canada_core_cpi_monthly_df = ak.macro_canada_core_cpi_monthly()
print(macro_canada_core_cpi_monthly_df)
```

**标签**: monthly, 指数, 宏观数据, canada, cpi, core, macro

---

#### ak.macro_canada_cpi_yearly

- **描述**: 东方财富-经济数据-加拿大-消费者物价指数年率
- **数据源**: http://data.eastmoney.com/cjsj/foreign_7_7.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): 注意单位: %
- `现值` (float64): 注意单位: %
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_canada_cpi_yearly_df = ak.macro_canada_cpi_yearly()
print(macro_canada_cpi_yearly_df)
```

**标签**: 指数, 宏观数据, canada, cpi, macro, yearly

---

#### ak.macro_canada_cpi_monthly

- **描述**: 东方财富-经济数据-加拿大-消费者物价指数月率
- **数据源**: http://data.eastmoney.com/cjsj/foreign_7_8.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): 注意单位: %
- `现值` (float64): 注意单位: %
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_canada_cpi_monthly_df = ak.macro_canada_cpi_monthly()
print(macro_canada_cpi_monthly_df)
```

**标签**: monthly, 指数, 宏观数据, canada, cpi, macro

---

#### ak.macro_canada_gdp_monthly

- **描述**: 东方财富-经济数据-加拿大-GDP 月率
- **数据源**: http://data.eastmoney.com/cjsj/foreign_7_9.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `时间` (object): -
- `前值` (float64): 注意单位: %
- `现值` (float64): 注意单位: %
- `发布日期` (object): -

**示例代码**:
```python
import akshare as ak

macro_canada_gdp_monthly_df = ak.macro_canada_gdp_monthly()
print(macro_canada_gdp_monthly_df)
```

**标签**: monthly, gdp, 宏观数据, canada, macro

---

#### ak.macro_cons_gold

- **描述**: 全球最大黄金 ETF—SPDR Gold Trust 持仓报告, 数据区间从 20041119-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_etf_gold
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `总库存` (float64): 注意单位: 吨
- `增持/减持` (float64): 注意单位: 吨
- `总价值` (float64): 注意单位: 美元

**示例代码**:
```python
import akshare as ak

macro_cons_gold_df = ak.macro_cons_gold()
print(macro_cons_gold_df)
```

**标签**: ETF, cons, gold, 宏观数据, macro

---

#### ak.macro_cons_silver

- **描述**: 全球最大白银 ETF--iShares Silver Trust 持仓报告, 数据区间从 20041202-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_etf_sliver
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `商品` (object): -
- `日期` (object): -
- `总库存` (float64): 注意单位: 吨
- `增持/减持` (float64): 注意单位: 吨
- `总价值` (float64): 注意单位: 美元

**示例代码**:
```python
import akshare as ak

macro_cons_silver_df = ak.macro_cons_silver()
print(macro_cons_silver_df)
```

**标签**: ETF, cons, 宏观数据, macro, silver

---

#### ak.macro_cons_opec_month

- **描述**: 欧佩克报告, 数据区间从 20170118-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_opec_report
- **使用限制**: 单次返回所有历史数据, 以网页数据为准.

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `阿尔及利亚` (float64): -
- `安哥拉` (float64): -
- `厄瓜多尔` (float64): -
- `加蓬` (float64): -
- `伊朗` (float64): -
- `伊拉克` (float64): -
- `科威特` (float64): -
- `利比亚` (float64): -
- `尼日利亚` (float64): -
- `沙特` (float64): -
- `阿联酋` (float64): -
- `委内瑞拉` (float64): -
- `欧佩克产量` (float64): -

**示例代码**:
```python
import akshare as ak

macro_cons_opec_month_df = ak.macro_cons_opec_month()
print(macro_cons_opec_month_df)
```

**标签**: cons, month, 宏观数据, opec, macro

---

#### ak.macro_euro_lme_holding

- **描述**: 伦敦金属交易所(LME)-持仓报告, 数据区间从 20151022-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_lme_traders_report
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (-): -
- `铜-多头仓位` (-): -
- `...` (-): ...
- `铝-净仓位` (-): -

**示例代码**:
```python
import akshare as ak

macro_euro_lme_holding_df = ak.macro_euro_lme_holding()
print(macro_euro_lme_holding_df)
```

**标签**: lme, holding, euro, 宏观数据, macro

---

#### ak.macro_euro_lme_stock

- **描述**: 伦敦金属交易所(LME)-库存报告, 数据区间从 20140702-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_lme_report
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (-): -
- `铜-库存` (-): -
- `...` (...): ...
- `镍-注销仓单` (-): -

**示例代码**:
```python
import akshare as ak

macro_euro_lme_stock_df = ak.macro_euro_lme_stock()
print(macro_euro_lme_stock_df)
```

**标签**: lme, stock, euro, 宏观数据, macro

---

#### ak.macro_usa_cftc_nc_holding

- **描述**: 美国商品期货交易委员会CFTC外汇类非商业持仓报告, 数据区间从 19830107-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_cftc_nc_report
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `美元-多头仓位` (float64): -
- `...` (...): -
- `澳元-净仓位` (float64): -

**示例代码**:
```python
import akshare as ak

macro_usa_cftc_nc_holding_df = ak.macro_usa_cftc_nc_holding()
print(macro_usa_cftc_nc_holding_df)
```

**标签**: usa, 外汇, holding, cftc, 宏观数据, macro, nc, 期货

---

#### ak.macro_usa_cftc_c_holding

- **描述**: 美国商品期货交易委员会CFTC商品类非商业持仓报告, 数据区间从 19830107-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_cftc_c_report
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `纽约原油-多头仓位` (float64): -
- `...` (...): -
- `玉米-净仓位` (float64): -

**示例代码**:
```python
import akshare as ak

macro_usa_cftc_c_holding_df = ak.macro_usa_cftc_c_holding()
print(macro_usa_cftc_c_holding_df)
```

**标签**: usa, holding, cftc, 宏观数据, macro, 期货

---

#### ak.macro_usa_cftc_merchant_currency_holding

- **描述**: 美国商品期货交易委员会CFTC外汇类商业持仓报告, 数据区间从 19860115-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_cftc_merchant_currency
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `美元-多头仓位` (float64): -
- `...` (...): -
- `澳元-净仓位` (float64): -

**示例代码**:
```python
import akshare as ak

macro_usa_cftc_merchant_currency_holding_df = ak.macro_usa_cftc_merchant_currency_holding()
print(macro_usa_cftc_merchant_currency_holding_df)
```

**标签**: usa, 外汇, currency, holding, cftc, 宏观数据, 期货, macro, merchant

---

#### ak.macro_usa_cftc_merchant_goods_holding

- **描述**: 美国商品期货交易委员会 CFTC 商品类商业持仓报告, 数据区间从 19860115-至今
- **数据源**: https://datacenter.jin10.com/reportType/dc_cftc_merchant_goods
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `纽约原油-多头仓位` (float64): -
- `...` (...): -
- `玉米-净仓位` (float64): -

**示例代码**:
```python
import akshare as ak

macro_usa_cftc_merchant_goods_holding_df = ak.macro_usa_cftc_merchant_goods_holding()
print(macro_usa_cftc_merchant_goods_holding_df)
```

**标签**: usa, holding, cftc, 宏观数据, 期货, goods, macro, merchant

---

#### ak.macro_usa_cme_merchant_goods_holding

- **描述**: CME-贵金属, 数据区间从 20180405-至今
- **数据源**: https://datacenter.jin10.com/org
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `品种` (object): -
- `成交量` (float64): -

**示例代码**:
```python
import akshare as ak

macro_usa_cme_merchant_goods_holding_df = ak.macro_usa_cme_merchant_goods_holding()
print(macro_usa_cme_merchant_goods_holding_df)
```

**标签**: usa, cme, holding, 宏观数据, goods, macro, merchant

---

#### ak.macro_info_ws

- **描述**: 华尔街见闻-日历-宏观
- **数据源**: https://wallstreetcn.com/calendar
- **使用限制**: 单次返回指定 date 的数据

**输入参数**:
- `date` (str)*: date="20240514"

**输出字段**:
- `时间` (object): -
- `地区` (object): -
- `事件` (object): -
- `重要性` (int64): -
- `今值` (float64): -
- `预期` (float64): -
- `前值` (float64): -
- `链接` (object): -

**示例代码**:
```python
import akshare as ak

macro_info_ws_df = ak.macro_info_ws(date="20240514")
print(macro_info_ws_df)
```

**标签**: 宏观, 宏观数据, info, macro, ws

---

#### ak.news_economic_baidu

- **描述**: 全球宏观指标重大事件
- **数据源**: https://gushitong.baidu.com/calendar
- **使用限制**: 单次返回指定 date 的所有历史数据

**输入参数**:
- `date` (str)*: date="20241107"

**输出字段**:
- `日期` (object): -
- `时间` (object): -
- `地区` (object): -
- `事件` (object): -
- `公布` (float64): -
- `预期` (float64): -
- `前值` (float64): -
- `重要性` (float64): 数值越大越重要

**示例代码**:
```python
import akshare as ak

news_economic_baidu_df = ak.news_economic_baidu(date="20241107")
print(news_economic_baidu_df)
```

**标签**: economic, 宏观, baidu, 宏观数据, news

---

### 指数数据 (87 个API)

#### ak.stock_zh_index_spot_em

- **描述**: 东方财富网-行情中心-沪深京指数
- **数据源**: https://quote.eastmoney.com/center/gridlist.html#index_sz
- **使用限制**: 单次返回所有指数的实时行情数据

**输入参数**:
- `symbol` (str)*: symbol="上证系列指数"；choice of {"沪深重要指数", "上证系列指数", "深证系列指数", "指数成份", "中证系列指数"}

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌额` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `成交量` (float64): -
- `成交额` (float64): -
- `振幅` (float64): 注意单位: %
- `最高` (float64): -
- `最低` (float64): -
- `今开` (float64): -
- `昨收` (float64): -
- `量比` (float64): -

**示例代码**:
```python
import akshare as ak

stock_zh_index_spot_em_df = ak.stock_zh_index_spot_em(symbol="上证系列指数")
print(stock_zh_index_spot_em_df)
```

**标签**: zh, 行情, stock, index, 指数, spot, em, 指数数据

---

#### ak.stock_zh_index_spot_sina

- **描述**: 新浪财经-中国股票指数数据
- **数据源**: https://vip.stock.finance.sina.com.cn/mkt/#hs_s
- **使用限制**: 单次返回所有指数的实时行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌额` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `昨收` (float64): -
- `今开` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `成交量` (float64): 注意单位: 手
- `成交额` (float64): 注意单位: 元

**示例代码**:
```python
import akshare as ak

stock_zh_index_spot_sina_df = ak.stock_zh_index_spot_sina()
print(stock_zh_index_spot_sina_df)
```

**标签**: zh, stock, index, 指数, spot, sina, 股票, 指数数据

---

#### ak.stock_zh_index_daily

- **描述**: 股票指数的历史数据按日频率更新
- **数据源**: https://finance.sina.com.cn/realstock/company/sz399552/nc.shtml(示例)
- **使用限制**: 单次返回指定 symbol 的所有历史行情数据

**输入参数**:
- `symbol` (str)*: symbol="sz399552"

**输出字段**:
- `date` (object): 新浪的数据开始时间, 不是该指数的上市时间
- `open` (float64): -
- `high` (float64): -
- `low` (float64): -
- `close` (float64): -
- `volume` (int64): -

**示例代码**:
```python
import akshare as ak

stock_zh_index_daily_df = ak.stock_zh_index_daily(symbol="sz399552")
print(stock_zh_index_daily_df)
```

**标签**: zh, stock, index, 指数, 历史, daily, 股票, 指数数据

---

#### ak.stock_zh_index_daily_tx

- **描述**: 股票指数(或者股票)历史行情数据
- **数据源**: https://gu.qq.com/sh000919/zs
- **使用限制**: 单次返回具体某个股票指数(或者股票)的所有历史行情数据

**输入参数**:
- `symbol` (str)*: symbol="sh000919"

**输出字段**:
- `date` (object): 腾讯的数据开始时间, 不是证券上市时间
- `open` (float64): -
- `close` (float64): -
- `high` (float64): -
- `low` (float64): -
- `amount` (float64): 注意单位: 手

**示例代码**:
```python
import akshare as ak

stock_zh_index_daily_tx_df = ak.stock_zh_index_daily_tx(symbol="sh000919")
print(stock_zh_index_daily_tx_df)
```

**标签**: zh, 行情, stock, index, 指数, 历史, daily, 股票, 指数数据, tx

---

#### ak.stock_zh_index_daily_em

- **描述**: 东方财富股票指数数据, 历史数据按日频率更新
- **数据源**: http://quote.eastmoney.com/center/hszs.html
- **使用限制**: 单次返回具体指数的所有历史行情数据

**输入参数**:
- `symbol` (str)*: symbol="sz399552"; 支持 sz: 深交所, sh: 上交所, bj: 北交所, csi: 中证指数 + id(000905)
- `start_date` (str)*: start_date="19900101"
- `end_date` (str)*: end_date="20500101"

**输出字段**:
- `date` (object): 东方财富的数据开始时间, 不是证券上市时间
- `open` (float64): -
- `close` (float64): -
- `high` (float64): -
- `low` (float64): -
- `volume` (int64): -
- `amount` (float64): -

**示例代码**:
```python
import akshare as ak

stock_zh_index_daily_em_df = ak.stock_zh_index_daily_em(symbol="sz399812")
print(stock_zh_index_daily_em_df)
```

**标签**: zh, 股票, stock, index, 指数, 历史, daily, em, 指数数据

---

#### ak.index_zh_a_hist

- **描述**: 东方财富网-中国股票指数-行情数据
- **数据源**: http://quote.eastmoney.com/center/hszs.html
- **使用限制**: 单次返回具体指数指定 period 从 start_date 到 end_date 的之间的近期数据

**输入参数**:
- `symbol` (str)*: symbol="399282"; 指数代码，此处不用市场标识
- `period` (str)*: period="daily"; choice of {'daily', 'weekly', 'monthly'}
- `start_date` (str)*: start_date="19700101"; 开始日期
- `end_date` (str)*: end_date="22220101"; 结束时间

**输出字段**:
- `日期` (object): 交易日
- `开盘` (float64): 开盘价
- `收盘` (float64): 收盘价
- `最高` (float64): 最高价
- `最低` (float64): 最低价
- `成交量` (int32): 注意单位: 手
- `成交额` (float64): 注意单位: 元
- `振幅` (float64): 注意单位: %
- `涨跌幅` (float64): 注意单位: %
- `涨跌额` (float64): 注意单位: 元
- `换手率` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

index_zh_a_hist_df = ak.index_zh_a_hist(symbol="000016", period="daily", start_date="19700101", end_date="22220101")
print(index_zh_a_hist_df)
```

**标签**: zh, 行情, index, 指数, hist, 股票, 指数数据

---

#### ak.index_zh_a_hist_min_em

- **描述**: 东方财富网-指数数据-分时行情
- **数据源**: https://quote.eastmoney.com/center/hszs.html
- **使用限制**: 单次返回具体指数指定 period 从 start_date 到 end_date 的之间的近期数据，该接口不能返回所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="399006"; 指数代码，此处不用市场标识
- `period` (str)*: period="1"; choice of {'1', '5', '15', '30', '60'}, 其中 1 分钟数据只能返回当前的, 其余只能返回近期的数据
- `start_date` (str)*: start_date="1979-09-01 09:32:00"; 开始日期时间
- `end_date` (str)*: end_date="2222-01-01 09:32:00"; 结束时间时间

**输出字段**:
- `时间` (object): 交易日
- `开盘` (float64): 开盘价
- `收盘` (float64): 收盘价
- `最高` (float64): 最高价
- `最低` (float64): 最低价
- `成交量` (int64): 注意单位: 手
- `成交额` (float64): 注意单位: 元
- `均价` (float64): -

**示例代码**:
```python
import akshare as ak

index_zh_a_hist_min_em_df = ak.index_zh_a_hist_min_em(symbol="000001", period="1", start_date="2023-12-11 09:30:00", end_date="2023-12-11 19:00:00")
print(index_zh_a_hist_min_em_df)
```

**标签**: zh, em, 行情, index, 指数, hist, min, 指数数据

---

#### ak.stock_hk_index_spot_sina

- **描述**: 新浪财经-行情中心-港股指数
- **数据源**: https://vip.stock.finance.sina.com.cn/mkt/#zs_hk
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌额` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `昨收` (float64): -
- `今开` (float64): -
- `最高` (float64): -
- `最低` (float64): -

**示例代码**:
```python
import akshare as ak

stock_hk_index_spot_sina_df = ak.stock_hk_index_spot_sina()
print(stock_hk_index_spot_sina_df)
```

**标签**: stock, index, 指数, hk, spot, sina, 行情, 指数数据

---

#### ak.stock_hk_index_daily_sina

- **描述**: 新浪财经-港股指数-历史行情数据
- **数据源**: https://stock.finance.sina.com.cn/hkstock/quotes/CES100.html
- **使用限制**: 单次返回指定 symbol 的所有数据

**输入参数**:
- `symbol` (str)*: symbol="CES100"

**输出字段**:
- `date` (object): -
- `open` (object): -
- `close` (float64): -
- `high` (float64): -
- `low` (float64): 注意单位: %
- `volume` (float64): -

**示例代码**:
```python
import akshare as ak

stock_hk_index_daily_sina_df = ak.stock_hk_index_daily_sina(symbol="CES100")
print(stock_hk_index_daily_sina_df)
```

**标签**: stock, index, 指数, hk, 历史, daily, sina, 行情, 指数数据

---

#### ak.stock_hk_index_spot_em

- **描述**: 东方财富网-行情中心-港股-指数实时行情
- **数据源**: https://quote.eastmoney.com/center/gridlist.html#hk_index
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `内部编号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌额` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `今开` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `昨收` (float64): -
- `成交量` (float64): -
- `成交额` (float64): 注意单位: 港元

**示例代码**:
```python
import akshare as ak

stock_hk_index_spot_em_df = ak.stock_hk_index_spot_em()
print(stock_hk_index_spot_em_df)
```

**标签**: 行情, stock, index, 指数, hk, spot, 实时, em, 指数数据

---

#### ak.stock_hk_index_daily_em

- **描述**: 东方财富网-港股-股票指数数据
- **数据源**: https://quote.eastmoney.com/gb/zsHSTECF2L.html
- **使用限制**: 单次返回指定 symbol 的所有数据

**输入参数**:
- `symbol` (str)*: symbol="HSTECF2L"; 可以通过 ak.stock_hk_index_spot_em() 获取

**输出字段**:
- `date` (object): -
- `open` (float64): -
- `high` (float64): -
- `low` (float64): -
- `latest` (float64): 最新价

**示例代码**:
```python
import akshare as ak

stock_zh_index_daily_em_df = ak.stock_hk_index_daily_em(symbol="HSTECF2L")
print(stock_zh_index_daily_em_df)
```

**标签**: 股票, stock, index, 指数, hk, daily, em, 指数数据

---

#### ak.index_us_stock_sina

- **描述**: 新浪财经-美股指数行情
- **数据源**: https://stock.finance.sina.com.cn/usstock/quotes/.IXIC.html

**输入参数**:
- `symbol` (str)*: symbol=".INX"; choice of {".IXIC", ".DJI", ".INX", ".NDX"}

**输出字段**:
- `date` (object): -
- `open` (float64): -
- `high` (float64): -
- `low` (float64): -
- `close` (float64): -
- `volume` (int64): -
- `amount` (int64): -

**示例代码**:
```python
import akshare as ak

index_us_stock_sina_df = ak.index_us_stock_sina(symbol=".INX")
print(index_us_stock_sina_df)
```

**标签**: stock, index, 指数, us, sina, 行情, 指数数据

---

#### ak.index_global_spot_em

- **描述**: 东方财富网-行情中心-全球指数-实时行情数据
- **数据源**: https://quote.eastmoney.com/center/gridlist.html#global_qtzs

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (object): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌额` (float64): -
- `涨跌幅` (float64): -
- `开盘价` (float64): -
- `最高价` (float64): -
- `最低价` (float64): -
- `昨收价` (float64): -
- `振幅` (float64): -
- `最新行情时间` (object): 注意是指数所在地的时间

**示例代码**:
```python
import akshare as ak

index_global_spot_em_df = ak.index_global_spot_em()
print(index_global_spot_em_df)
```

**标签**: global, 行情, index, 指数, spot, 实时, em, 指数数据

---

#### ak.index_global_hist_em

- **描述**: 东方财富网-行情中心-全球指数-历史行情数据
- **数据源**: https://quote.eastmoney.com/gb/zsUDI.html

**输入参数**:
- `symbol` (str)*: symbol="美元指数"; 可以通过 ak.index_global_spot_em() 获取

**输出字段**:
- `日期` (object): -
- `代码` (object): -
- `名称` (object): -
- `今开` (float64): -
- `最新价` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `振幅` (float64): 主要单位: %

**示例代码**:
```python
import akshare as ak

index_global_hist_em_df = ak.index_global_hist_em(symbol="美元指数")
print(index_global_hist_em_df)
```

**标签**: global, 行情, index, 指数, 历史, hist, em, 指数数据

---

#### ak.index_global_hist_sina

- **描述**: 新浪财经-行情中心-环球市场-历史行情
- **数据源**: https://finance.sina.com.cn/stock/globalindex/quotes/UKX

**输入参数**:
- `symbol` (str)*: symbol="瑞士股票指数"; 可以通过 ak.index_global_name_table() 获取

**输出字段**:
- `date` (object): -
- `open` (object): -
- `high` (object): -
- `low` (float64): -
- `close` (float64): -
- `volume` (float64): -

**示例代码**:
```python
import akshare as ak

index_global_hist_sina_df = ak.index_global_hist_sina(symbol="瑞士股票指数")
print(index_global_hist_sina_df)
```

**标签**: global, index, 历史, hist, sina, 行情, 指数数据

---

#### ak.index_stock_cons

- **描述**: 指定指数的最新成份股票信息, 注意该接口返回的数据有部分是重复会导致数据缺失, 可以调用 **ak.index_stock_cons_sina()** 获取主流指数数据, 或调用**ak.index_stock_cons_csindex()**获取中证指数网提供的成分数据
- **数据源**: http://vip.stock.finance.sina.com.cn/corp/view/vII_NewestComponent.php?page=1&indexid=399639

**输入参数**:
- `symbol` (str)*: symbol="000300", 获取沪深 300 最新成份股, 指数代码见 **股票指数信息一览表**

**输出字段**:
- `品种代码` (object): 股票代码
- `品种名称` (object): 股票名称
- `纳入日期` (object): 成份股纳入日期

**示例代码**:
```python
import akshare as ak

index_stock_info_df = ak.index_stock_info()
print(index_stock_info_df)
```

**标签**: stock, index, cons, 指数, 股票, 指数数据

---

#### ak.index_stock_cons_csindex

- **描述**: 中证指数网站-成份股目录，可以通过 ak.index_csindex_all() 获取所有指数
- **数据源**: http://www.csindex.com.cn/zh-CN/indices/index-detail/000300

**输入参数**:
- `symbol` (str)*: symbol="000300"; 指数代码

**输出字段**:
- `日期` (object): -
- `指数代码` (object): -
- `指数名称` (object): -
- `指数英文名称` (object): -
- `成分券代码` (object): -
- `成分券名称` (object): -
- `成分券英文名称` (object): -
- `交易所` (object): -
- `交易所英文名称` (object): -

**示例代码**:
```python
import akshare as ak

index_stock_cons_csindex_df = ak.index_stock_cons_csindex(symbol="000300")
print(index_stock_cons_csindex_df)
```

**标签**: csindex, stock, index, cons, 指数, 指数数据

---

#### ak.index_stock_cons_weight_csindex

- **描述**: 中证指数网站-成份股权重
- **数据源**: http://www.csindex.com.cn/zh-CN/indices/index-detail/000300

**输入参数**:
- `symbol` (str)*: symbol="000300"; 指数代码

**输出字段**:
- `日期` (object): -
- `指数代码` (object): -
- `指数名称` (object): -
- `指数英文名称` (object): -
- `成分券代码` (object): -
- `成分券名称` (object): -
- `成分券英文名称` (object): -
- `交易所` (object): -
- `交易所英文名称` (object): -
- `权重` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

index_stock_cons_weight_csindex_df = ak.index_stock_cons_weight_csindex(symbol="000300")
print(index_stock_cons_weight_csindex_df)
```

**标签**: csindex, stock, index, cons, weight, 指数, 指数数据

---

#### ak.index_all_cni

- **描述**: 国证指数-最近交易日的所有指数的代码和基本信息
- **数据源**: http://www.cnindex.com.cn/zh_indices/sese/index.html?act_menu=1&index_type=-1

**输入参数**:
- `-` (-): -

**输出字段**:
- `指数代码` (object): -
- `指数简称` (object): -
- `样本数` (int64): -
- `收盘点位` (float64): -
- `涨跌幅` (float64): -
- `PE滚动` (float64): -
- `成交量` (float64): 注意单位: 债券指数成交量单位为亿张，非债券指数成交量单位为万手
- `成交额` (float64): 注意单位: 亿元
- `总市值` (float64): 注意单位: 亿元
- `自由流通市值` (float64): 注意单位: 亿元

**示例代码**:
```python
import akshare as ak

index_all_cni_df = ak.index_all_cni()
print(index_all_cni_df)
```

**标签**: index, cni, 指数, all, 指数数据

---

#### ak.index_hist_cni

- **描述**: 国证指数-具体指数的日频率行情数据
- **数据源**: http://www.cnindex.com.cn/module/index-detail.html?act_menu=1&indexCode=399001

**输入参数**:
- `symbol` (str)*: symbol="399005"; 从 ak.index_all_cni() 接口获取指数代码
- `start_date` (str)*: start_date="20230114"
- `end_date` (str)*: end_date="20240114"

**输出字段**:
- `日期` (object): -
- `开盘价` (float64): -
- `最高价` (float64): -
- `最低价` (float64): -
- `收盘价` (float64): -
- `涨跌幅` (float64): -
- `成交量` (float64): 注意单位: 万手
- `成交额` (float64): 注意单位: 亿元

**示例代码**:
```python
import akshare as ak

index_hist_cni_df = ak.index_hist_cni(symbol="399005", start_date="20230114", end_date="20240114")
print(index_hist_cni_df)
```

**标签**: index, cni, 指数, hist, 行情, 指数数据

---

#### ak.index_detail_cni

- **描述**: 国证指数-指数样本详情数据
- **数据源**: http://www.cnindex.com.cn/module/index-detail.html?act_menu=1&indexCode=399001

**输入参数**:
- `symbol` (str)*: symbol='399001'; 从 **ak.index_all_cni()** 接口获取指数代码
- `date` (str)*: date='202404'; 指定年月

**输出字段**:
- `日期` (object): -
- `样本代码` (object): -
- `样本简称` (object): -
- `所属行业` (object): -
- `自由流通市值` (float64): 注意单位: 亿元
- `总市值` (float64): 注意单位: 亿元
- `权重` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

index_detail_cni_df = ak.index_detail_cni(symbol='399001', date='202404')
print(index_detail_cni_df)
```

**标签**: index, cni, 指数, detail, 指数数据

---

#### ak.index_detail_hist_cni

- **描述**: 国证指数-历史样本数据
- **数据源**: http://www.cnindex.com.cn/module/index-detail.html?act_menu=1&indexCode=399001

**输入参数**:
- `symbol` (str)*: symbol='399005'; 从 **ak.index_all_cni()** 接口获取指数代码
- `date` (str)*: date='202201', 默认空返回所有数据; date="202201", 则返回 2022 年 1 月的全部数据

**输出字段**:
- `日期` (object): -
- `样本代码` (object): -
- `样本简称` (object): -
- `所属行业` (object): -
- `自由流通市值` (float64): 注意单位: 亿元
- `总市值` (float64): 注意单位: 亿元
- `权重` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

index_detail_hist_cni_df = ak.index_detail_hist_cni(symbol='399005', date='202201')
print(index_detail_hist_cni_df)
```

**标签**: index, cni, 指数, 历史, hist, detail, 指数数据

---

#### ak.index_detail_hist_adjust_cni

- **描述**: 国证指数-样本详情-历史调样
- **数据源**: http://www.cnindex.com.cn/module/index-detail.html?act_menu=1&indexCode=399001

**输入参数**:
- `symbol` (str)*: symbol='399005'; 从 **ak.index_all_cni()** 接口获取指数代码

**输出字段**:
- `开始日期` (object): -
- `结束日期` (object): -
- `样本代码` (object): -
- `样本简称` (object): -
- `所属行业` (object): -
- `调整类型` (object): -

**示例代码**:
```python
import akshare as ak

index_detail_hist_adjust_cni_df = ak.index_detail_hist_adjust_cni(symbol='399005')
print(index_detail_hist_adjust_cni_df)
```

**标签**: index, cni, 指数, 历史, hist, adjust, detail, 指数数据

---

#### ak.index_option_50etf_qvix

- **描述**: 50ETF 期权波动率指数 QVIX; 又称中国版的恐慌指数
- **数据源**: http://1.optbbs.com/s/vix.shtml?50ETF
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `date` (object): -
- `open` (float64): -
- `high` (float64): -
- `low` (float64): -
- `close` (float64): -

**示例代码**:
```python
import akshare as ak

index_option_50etf_qvix_df = ak.index_option_50etf_qvix()
print(index_option_50etf_qvix_df)
```

**标签**: qvix, ETF, index, option, 指数, 50etf, 指数数据

---

#### ak.index_option_50etf_min_qvix

- **描述**: 50ETF 期权波动率指数-分时
- **数据源**: http://1.optbbs.com/s/vix.shtml?50ETF
- **使用限制**: 单次返回最近交易日的分时数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `time` (object): -
- `qvix` (float64): -

**示例代码**:
```python
import akshare as ak

index_option_50etf_min_qvix_df = ak.index_option_50etf_min_qvix()
print(index_option_50etf_min_qvix_df)
```

**标签**: qvix, ETF, index, option, 指数, 50etf, min, 指数数据

---

#### ak.index_option_300etf_qvix

- **描述**: 300ETF 期权波动率指数 QVIX
- **数据源**: https://1.optbbs.com/s/vix.shtml?300ETF
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `date` (object): -
- `open` (float64): -
- `high` (float64): -
- `low` (float64): -
- `close` (float64): -

**示例代码**:
```python
import akshare as ak

index_option_300etf_qvix_df = ak.index_option_300etf_qvix()
print(index_option_300etf_qvix_df)
```

**标签**: qvix, ETF, index, option, 指数, 300etf, 指数数据

---

#### ak.index_option_300etf_min_qvix

- **描述**: 300ETF 期权波动率指数-分时
- **数据源**: https://1.optbbs.com/s/vix.shtml?300ETF
- **使用限制**: 单次返回最近交易日的分时数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `time` (object): -
- `qvix` (float64): -

**示例代码**:
```python
import akshare as ak

index_option_300etf_min_qvix_df = ak.index_option_300etf_min_qvix()
print(index_option_300etf_min_qvix_df)
```

**标签**: qvix, ETF, index, option, 指数, 300etf, min, 指数数据

---

#### ak.index_option_500etf_qvix

- **描述**: 500ETF 期权波动率指数 QVIX
- **数据源**: http://1.optbbs.com/s/vix.shtml?500ETF
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `date` (object): -
- `open` (float64): -
- `high` (float64): -
- `low` (float64): -
- `close` (float64): -

**示例代码**:
```python
import akshare as ak

index_option_500etf_qvix_df = ak.index_option_500etf_qvix()
print(index_option_500etf_qvix_df)
```

**标签**: qvix, ETF, index, option, 指数, 500etf, 指数数据

---

#### ak.index_option_500etf_min_qvix

- **描述**: 500ETF 期权波动率指数-分时
- **数据源**: http://1.optbbs.com/s/vix.shtml?500ETF
- **使用限制**: 单次返回最近交易日的分时数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `time` (object): -
- `qvix` (float64): -

**示例代码**:
```python
import akshare as ak

index_option_500etf_min_qvix_df = ak.index_option_500etf_min_qvix()
print(index_option_500etf_min_qvix_df)
```

**标签**: qvix, ETF, index, option, 指数, 500etf, min, 指数数据

---

#### ak.index_option_cyb_qvix

- **描述**: 创业板 期权波动率指数 QVIX
- **数据源**: http://1.optbbs.com/s/vix.shtml?CYB
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `date` (object): -
- `open` (float64): -
- `high` (float64): -
- `low` (float64): -
- `close` (float64): -

**示例代码**:
```python
import akshare as ak

index_option_cyb_qvix_df = ak.index_option_cyb_qvix()
print(index_option_cyb_qvix_df)
```

**标签**: qvix, index, option, 指数, cyb, 指数数据

---

#### ak.index_option_cyb_min_qvix

- **描述**: 创业板 期权波动率指数-分时
- **数据源**: http://1.optbbs.com/s/vix.shtml?CYB
- **使用限制**: 单次返回最近交易日的分时数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `time` (object): -
- `qvix` (float64): -

**示例代码**:
```python
import akshare as ak

index_option_cyb_min_qvix_df = ak.index_option_cyb_min_qvix()
print(index_option_cyb_min_qvix_df)
```

**标签**: qvix, index, option, 指数, cyb, min, 指数数据

---

#### ak.index_option_kcb_qvix

- **描述**: 科创板 期权波动率指数 QVIX
- **数据源**: http://1.optbbs.com/s/vix.shtml?KCB
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `date` (object): -
- `open` (float64): -
- `high` (float64): -
- `low` (float64): -
- `close` (float64): -

**示例代码**:
```python
import akshare as ak

index_option_kcb_qvix_df = ak.index_option_kcb_qvix()
print(index_option_kcb_qvix_df)
```

**标签**: qvix, index, option, 指数, kcb, 指数数据

---

#### ak.index_option_kcb_min_qvix

- **描述**: 科创板 期权波动率指数-分时
- **数据源**: http://1.optbbs.com/s/vix.shtml?KCB
- **使用限制**: 单次返回最近交易日的分时数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `time` (object): -
- `qvix` (float64): -

**示例代码**:
```python
import akshare as ak

index_option_kcb_min_qvix_df = ak.index_option_kcb_min_qvix()
print(index_option_kcb_min_qvix_df)
```

**标签**: qvix, index, option, 指数, kcb, min, 指数数据

---

#### ak.index_option_100etf_qvix

- **描述**: 深证100ETF 期权波动率指数 QVIX
- **数据源**: http://1.optbbs.com/s/vix.shtml?100ETF
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `date` (object): -
- `open` (float64): -
- `high` (float64): -
- `low` (float64): -
- `close` (float64): -

**示例代码**:
```python
import akshare as ak

index_option_100etf_qvix_df = ak.index_option_100etf_qvix()
print(index_option_100etf_qvix_df)
```

**标签**: qvix, ETF, index, option, 指数, 100etf, 指数数据

---

#### ak.index_option_100etf_min_qvix

- **描述**: 深证100ETF 期权波动率指数-分时
- **数据源**: http://1.optbbs.com/s/vix.shtml?100ETF
- **使用限制**: 单次返回最近交易日的分时数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `time` (object): -
- `qvix` (float64): -

**示例代码**:
```python
import akshare as ak

index_option_100etf_min_qvix_df = ak.index_option_100etf_min_qvix()
print(index_option_100etf_min_qvix_df)
```

**标签**: qvix, ETF, index, option, 指数, 100etf, min, 指数数据

---

#### ak.index_option_300index_qvix

- **描述**: 中证300股指 期权波动率指数 QVIX
- **数据源**: http://1.optbbs.com/s/vix.shtml?Index
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `date` (object): -
- `open` (float64): -
- `high` (float64): -
- `low` (float64): -
- `close` (float64): -

**示例代码**:
```python
import akshare as ak

index_option_300index_qvix_df = ak.index_option_300index_qvix()
print(index_option_300index_qvix_df)
```

**标签**: qvix, index, option, 指数, 300index, 指数数据

---

#### ak.index_option_300index_min_qvix

- **描述**: 中证300股指 期权波动率指数-分时
- **数据源**: http://1.optbbs.com/s/vix.shtml?Index
- **使用限制**: 单次返回最近交易日的分时数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `time` (object): -
- `qvix` (float64): -

**示例代码**:
```python
import akshare as ak

index_option_300index_min_qvix_df = ak.index_option_300index_min_qvix()
print(index_option_300index_min_qvix_df)
```

**标签**: qvix, index, option, 指数, 300index, min, 指数数据

---

#### ak.index_option_1000index_qvix

- **描述**: 中证1000股指 期权波动率指数 QVIX
- **数据源**: http://1.optbbs.com/s/vix.shtml?Index1000
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `date` (object): -
- `open` (float64): -
- `high` (float64): -
- `low` (float64): -
- `close` (float64): -

**示例代码**:
```python
import akshare as ak

index_option_1000index_qvix_df = ak.index_option_1000index_qvix()
print(index_option_1000index_qvix_df)
```

**标签**: qvix, index, option, 指数, 1000index, 指数数据

---

#### ak.index_option_1000index_min_qvix

- **描述**: 中证1000股指 期权波动率指数-分时
- **数据源**: http://1.optbbs.com/s/vix.shtml?Index1000
- **使用限制**: 单次返回最近交易日的分时数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `time` (object): -
- `qvix` (float64): -

**示例代码**:
```python
import akshare as ak

index_option_1000index_min_qvix_df = ak.index_option_1000index_min_qvix()
print(index_option_1000index_min_qvix_df)
```

**标签**: qvix, index, option, 指数, 1000index, min, 指数数据

---

#### ak.index_option_50index_qvix

- **描述**: 上证50股指 期权波动率指数 QVIX
- **数据源**: http://1.optbbs.com/s/vix.shtml?50index
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `date` (object): -
- `open` (float64): -
- `high` (float64): -
- `low` (float64): -
- `close` (float64): -

**示例代码**:
```python
import akshare as ak

index_option_50index_qvix_df = ak.index_option_50index_qvix()
print(index_option_50index_qvix_df)
```

**标签**: 50index, qvix, index, option, 指数, 指数数据

---

#### ak.index_option_50index_min_qvix

- **描述**: 上证50股指 期权波动率指数-分时
- **数据源**: http://1.optbbs.com/s/vix.shtml?50index
- **使用限制**: 单次返回最近交易日的分时数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `time` (object): -
- `qvix` (float64): -

**示例代码**:
```python
import akshare as ak

index_option_50index_min_qvix_df = ak.index_option_50index_min_qvix()
print(index_option_50index_min_qvix_df)
```

**标签**: 50index, qvix, index, option, 指数, min, 指数数据

---

#### ak.sw_index_first_info

- **描述**: 申万一级行业信息
- **数据源**: https://legulegu.com/stockdata/sw-industry-overview#level1

**输入参数**:
- `-` (-): -

**输出字段**:
- `行业代码` (object): 
- `行业名称` (object): 
- `成份个数` (int64): 
- `静态市盈率` (float64): 
- `TTM(滚动)市盈率` (float64): 
- `市净率` (float64): 
- `静态股息率` (float64): 

**示例代码**:
```python
import akshare as ak

sw_index_first_info_df = ak.sw_index_first_info()
print(sw_index_first_info_df)
```

**标签**: index, info, sw, first, 指数数据

---

#### ak.sw_index_second_info

- **描述**: 申万二级行业信息
- **数据源**: https://legulegu.com/stockdata/sw-industry-overview#level1

**输入参数**:
- `-` (-): -

**输出字段**:
- `行业代码` (object): 
- `行业名称` (object): 
- `上级行业` (object): 
- `成份个数` (int64): 
- `静态市盈率` (float64): 
- `TTM(滚动)市盈率` (float64): 
- `市净率` (float64): 
- `静态股息率` (float64): 

**示例代码**:
```python
import akshare as ak

sw_index_second_info_df = ak.sw_index_second_info()
print(sw_index_second_info_df)
```

**标签**: second, index, info, sw, 指数数据

---

#### ak.sw_index_third_info

- **描述**: 申万三级行业信息
- **数据源**: https://legulegu.com/stockdata/sw-industry-overview#level1

**输入参数**:
- `-` (-): -

**输出字段**:
- `行业代码` (object): 
- `行业名称` (object): 
- `成份个数` (int64): 
- `静态市盈率` (float64): 
- `TTM(滚动)市盈率` (float64): 
- `市净率` (float64): 
- `静态股息率` (float64): 

**示例代码**:
```python
import akshare as ak

sw_index_third_info_df = ak.sw_index_third_info()
print(sw_index_third_info_df)
```

**标签**: index, third, info, sw, 指数数据

---

#### ak.sw_index_third_cons

- **描述**: 申万三级行业成份
- **数据源**: https://legulegu.com/stockdata/index-composition?industryCode=851921.SI

**输入参数**:
- `symbol` (str)*: symbol="850111.SI"; 行业代码; 可以通过 ak.sw_index_third_info() 获取所有行业代码

**输出字段**:
- `序号` (int64): 
- `股票代码` (object): 
- `股票简称` (object): 
- `纳入时间` (object): 
- `申万1级` (object): 
- `申万2级` (object): 
- `申万3级` (object): 
- `价格` (float64): 
- `市盈率` (float64): 
- `市盈率ttm` (float64): 
- `市净率` (float64): 
- `股息率` (float64): 注意单位: %
- `市值` (float64): 注意单位: 亿元
- `归母净利润同比增长(09-30)` (float64): 注意单位: %
- `归母净利润同比增长(06-30)` (float64): 注意单位: %
- `营业收入同比增长(09-30)` (float64): 注意单位: %
- `营业收入同比增长(06-30)` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

sw_index_third_cons_df = ak.sw_index_third_cons(symbol="850111.SI")
print(sw_index_third_cons_df)
```

**标签**: index, cons, third, sw, 指数数据

---

#### ak.spot_goods

- **描述**: 新浪财经-商品现货价格指数
- **数据源**: http://finance.sina.com.cn/futuremarket/spotprice.shtml#titlePos_0

**输入参数**:
- `symbol` (str)*: symbol="波罗的海干散货指数"; 指数目录请参考 **现货指数一览表**

**输出字段**:
- `日期` (object): 
- `指数` (float64): 
- `涨跌额` (float64): 
- `涨跌幅` (float64): 

**示例代码**:
```python
import akshare as ak

spot_goods_df = ak.spot_goods(symbol="波罗的海干散货指数")
print(spot_goods_df)
```

**标签**: goods, 指数, 指数数据, spot

---

#### ak.index_yw

- **描述**: 指定 symbol 的义乌小商品指数的近期历史数据
- **数据源**: https://www.ywindex.com/Home/Product/index/

**输入参数**:
- `symbol` (str)*: symbol="周价格指数"; choice of {"周价格指数", "月价格指数", "月景气指数"}

**输出字段**:
- `期数` (object): -
- `价格指数` (float64): -
- `场内价格指数` (float64): -
- `网上价格指数` (float64): -
- `订单价格指数` (float64): -
- `出口价格指数` (float64): -

**示例代码**:
```python
import akshare as ak

index_yw_df = ak.index_yw(symbol="周价格指数")
print(index_yw_df)
```

**标签**: index, 指数, 历史, yw, 指数数据

---

#### ak.index_kq_fz

- **描述**: 指定 symbol 的柯桥纺织品指数的所有历史数据
- **数据源**: http://www.kqindex.cn/flzs/jiage

**输入参数**:
- `symbol` (str)*: symbol="价格指数"; choice of {'价格指数', '景气指数', '外贸指数'}

**输出字段**:
- `期次` (object): -
- `指数` (float64): -
- `涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

index_kq_fz_df = ak.index_kq_fz(symbol="价格指数")
print(index_kq_fz_df)
```

**标签**: kq, fz, index, 指数, 历史, 指数数据

---

#### ak.index_kq_fashion

- **描述**: 指定 symbol 的柯桥时尚指数的所有数据
- **数据源**: http://ss.kqindex.cn:9559/rinder_web_kqsszs/index/index_page.do

**输入参数**:
- `symbol` (str)*: symbol="柯桥时尚指数"; choice of {'柯桥时尚指数', '时尚创意指数', '时尚设计人才数', '新花型推出数', '创意产品成交数', '创意企业数量', '时尚活跃度指数', '电商运行数', '时尚平台拓展数', '新产品销售额占比', '企业合作占比', '品牌传播费用', '时尚推广度指数', '国际交流合作次数', '企业参展次数', '外商驻点数量变化', '时尚评价指数'}

**输出字段**:
- `日期` (object): -
- `指数` (float64): -
- `涨跌值` (float64): -
- `涨跌幅` (float64): -

**示例代码**:
```python
import akshare as ak

index_kq_fashion_df = ak.index_kq_fashion(symbol='柯桥时尚指数')
print(index_kq_fashion_df)
```

**标签**: kq, index, fashion, 指数, 指数数据

---

#### ak.index_sugar_msweet

- **描述**: 沐甜科技数据中心-中国食糖指数
- **数据源**: http://www.msweet.com.cn/mtkj/sjzx13/index.html

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `综合价格` (float64): -
- `原糖价格` (float64): -
- `现货价格` (float64): -

**示例代码**:
```python
import akshare as ak

index_sugar_msweet_df = ak.index_sugar_msweet()
print(index_sugar_msweet_df)
```

**标签**: sugar, index, 指数, msweet, 指数数据

---

#### ak.index_inner_quote_sugar_msweet

- **描述**: 沐甜科技数据中心-配额内进口糖估算指数
- **数据源**: http://www.msweet.com.cn/mtkj/sjzx13/index.html

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `利润空间` (float64): -
- `泰国糖` (float64): -
- `泰国MA5` (float64): -
- `巴西MA5` (float64): -
- `利润MA5` (float64): -
- `巴西MA10` (float64): -
- `巴西糖` (float64): -
- `柳州现货价` (float64): -
- `广州现货价` (float64): -
- `泰国MA10` (float64): -
- `利润MA30` (float64): -
- `利润MA10` (float64): -

**示例代码**:
```python
import akshare as ak

index_inner_quote_sugar_msweet_df = ak.index_inner_quote_sugar_msweet()
print(index_inner_quote_sugar_msweet_df)
```

**标签**: sugar, index, 指数, quote, msweet, 指数数据, inner

---

#### ak.index_outer_quote_sugar_msweet

- **描述**: 沐甜科技数据中心-配额外进口糖估算指数
- **数据源**: http://www.msweet.com.cn/mtkj/sjzx13/index.html

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `巴西糖进口成本` (float64): -
- `泰国糖进口利润空间` (float64): -
- `巴西糖进口利润空间` (float64): -
- `泰国糖进口成本` (float64): -
- `日照现货价` (float64): -

**示例代码**:
```python
import akshare as ak

index_outer_quote_sugar_msweet_df = ak.index_outer_quote_sugar_msweet()
print(index_outer_quote_sugar_msweet_df)
```

**标签**: outer, sugar, index, 指数, quote, msweet, 指数数据

---

#### ak.index_eri

- **描述**: 浙江省排污权交易指数的数据
- **数据源**: https://zs.zjpwq.net/

**输入参数**:
- `symbol` (str)*: symbol="月度"; choice of {"月度", "季度"}

**输出字段**:
- `日期` (object): 
- `交易指数` (float64): 
- `成交量` (float64): 注意单位: 吨
- `成交额` (float64): 注意单位: 元

**示例代码**:
```python
import akshare as ak

index_eri_df = ak.index_eri(symbol="月度")
print(index_eri_df)
```

**标签**: index, 指数, eri, 指数数据

---

#### ak.drewry_wci_index

- **描述**: Drewry 集装箱指数的数据
- **数据源**: https://infogram.com/world-container-index-1h17493095xl4zj
- **使用限制**: 返回指定 symbol 的数据

**输入参数**:
- `symbol` (str)*: symbol="composite"; choice of {"composite", "shanghai-rotterdam", "rotterdam-shanghai", "shanghai-los angeles", "los angeles-shanghai", "shanghai-genoa", "new york-rotterdam", "rotterdam-new york"}

**输出字段**:
- `date` (object): 
- `wci` (float64): 

**示例代码**:
```python
import akshare as ak

drewry_wci_index_df = ak.drewry_wci_index(symbol="composite")
print(drewry_wci_index_df)
```

**标签**: index, 指数, drewry, wci, 指数数据

---

#### ak.index_price_cflp

- **描述**: 获取指定 symbol 的中国公路物流运价指数的数据
- **数据源**: http://index.0256.cn/expx.htm

**输入参数**:
- `symbol` (str)*: symbol="周指数"; choice of {"周指数", "月指数", "季度指数", "年度指数"}

**输出字段**:
- `日期` (object): -
- `定基指数` (float64): -
- `环比指数` (float64): -
- `同比指数` (float64): -

**示例代码**:
```python
import akshare as ak

index_price_cflp_df = ak.index_price_cflp(symbol="周指数")
print(index_price_cflp_df)
```

**标签**: cflp, index, 指数, price, 指数数据

---

#### ak.index_volume_cflp

- **描述**: 指定 symbol 的中国公路物流运量指数的数据
- **数据源**: http://index.0256.cn/expx.htm

**输入参数**:
- `symbol` (str)*: symbol="周指数"; choice of {"月指数", "季度指数", "年度指数"}

**输出字段**:
- `日期` (object): -
- `定基指数` (float64): -
- `环比指数` (float64): -
- `同比指数` (float64): -

**示例代码**:
```python
import akshare as ak

index_volume_cflp_df = ak.index_volume_cflp(symbol="月指数")
print(index_volume_cflp_df)
```

**标签**: cflp, index, 指数, volume, 指数数据

---

#### ak.stock_zh_index_hist_csindex

- **描述**: 中证指数日频率的数据
- **数据源**: https://www.csindex.com.cn/zh-CN/indices/index-detail/H30374#/indices/family/detail?indexCode=H30374
- **使用限制**: 该接口返回指定 symbol 的 start_date 和 end_date 的指数日频率数据

**输入参数**:
- `symbol` (str)*: symbol="000928"; 指数代码
- `start_date` (str)*: start_date="20180526"
- `end_date` (str)*: end_date="20240604"

**输出字段**:
- `日期` (object): -
- `指数代码` (object): -
- `指数中文全称` (object): -
- `指数中文简称` (object): -
- `指数英文全称` (object): -
- `指数英文简称` (object): -
- `开盘` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `收盘` (float64): -
- `涨跌` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `成交量` (float64): 注意单位: 万手
- `成交金额` (float64): 注意单位: 亿元
- `样本数量` (float64): -
- `滚动市盈率` (float64): -

**示例代码**:
```python
import akshare as ak

stock_zh_index_hist_csindex_df = ak.stock_zh_index_hist_csindex(symbol="000928", start_date="20100101", end_date="20240604")
print(stock_zh_index_hist_csindex_df)
```

**标签**: csindex, zh, stock, index, 指数, hist, 指数数据

---

#### ak.index_pmi_com_cx

- **描述**: 财新数据-指数报告-财新中国 PMI-综合 PMI
- **数据源**: https://yun.ccxe.com.cn/indices/pmi
- **使用限制**: 该接口返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `综合PMI` (float64): -
- `变化值` (float64): -

**示例代码**:
```python
import akshare as ak

index_pmi_com_cx_df = ak.index_pmi_com_cx()
print(index_pmi_com_cx_df)
```

**标签**: pmi, cx, index, 指数, com, 指数数据

---

#### ak.index_pmi_man_cx

- **描述**: 财新数据-指数报告-财新中国 PMI-制造业 PMI
- **数据源**: https://yun.ccxe.com.cn/indices/pmi
- **使用限制**: 该接口返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `制造业PMI` (float64): -
- `变化值` (float64): -

**示例代码**:
```python
import akshare as ak

index_pmi_man_cx_df = ak.index_pmi_man_cx()
print(index_pmi_man_cx_df)
```

**标签**: pmi, cx, index, 指数, man, 指数数据

---

#### ak.index_pmi_ser_cx

- **描述**: 财新数据-指数报告-财新中国 PMI-服务业 PMI
- **数据源**: https://yun.ccxe.com.cn/indices/pmi
- **使用限制**: 该接口返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `服务业PMI` (float64): -
- `变化值` (float64): -

**示例代码**:
```python
import akshare as ak

index_pmi_ser_cx_df = ak.index_pmi_ser_cx()
print(index_pmi_ser_cx_df)
```

**标签**: pmi, cx, index, 指数数据, 指数, ser

---

#### ak.index_dei_cx

- **描述**: 财新指数-数字经济指数
- **数据源**: https://yun.ccxe.com.cn/indices/dei
- **使用限制**: 该接口返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `数字经济指数` (float64): -
- `变化值` (float64): -

**示例代码**:
```python
import akshare as ak

index_dei_cx_df = ak.index_dei_cx()
print(index_dei_cx_df)
```

**标签**: cx, index, 指数, dei, 指数数据

---

#### ak.index_ii_cx

- **描述**: 财新指数-产业指数
- **数据源**: https://yun.ccxe.com.cn/indices/dei
- **使用限制**: 该接口返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `产业指数` (float64): -
- `变化值` (float64): -

**示例代码**:
```python
import akshare as ak

index_ii_cx_df = ak.index_ii_cx()
print(index_ii_cx_df)
```

**标签**: cx, index, ii, 指数, 指数数据

---

#### ak.index_si_cx

- **描述**: 财新指数-溢出指数
- **数据源**: https://yun.ccxe.com.cn/indices/dei
- **使用限制**: 该接口返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `溢出指数` (float64): -
- `变化值` (float64): -

**示例代码**:
```python
import akshare as ak

index_si_cx_df = ak.index_si_cx()
print(index_si_cx_df)
```

**标签**: cx, index, 指数, si, 指数数据

---

#### ak.index_fi_cx

- **描述**: 财新指数-融合指数
- **数据源**: https://yun.ccxe.com.cn/indices/dei
- **使用限制**: 该接口返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `融合指数` (float64): -
- `变化值` (float64): -

**示例代码**:
```python
import akshare as ak

index_fi_cx_df = ak.index_fi_cx()
print(index_fi_cx_df)
```

**标签**: cx, index, 指数, fi, 指数数据

---

#### ak.index_bi_cx

- **描述**: 财新指数-基础指数
- **数据源**: https://yun.ccxe.com.cn/indices/dei
- **使用限制**: 该接口返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `基础指数` (float64): -
- `变化值` (float64): -

**示例代码**:
```python
import akshare as ak

index_bi_cx_df = ak.index_bi_cx()
print(index_bi_cx_df)
```

**标签**: cx, index, 指数, bi, 指数数据

---

#### ak.index_nei_cx

- **描述**: 财新指数-中国新经济指数
- **数据源**: https://yun.ccxe.com.cn/indices/nei
- **使用限制**: 该接口返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `中国新经济指数` (float64): -
- `变化值` (float64): -

**示例代码**:
```python
import akshare as ak

index_nei_cx_df = ak.index_nei_cx()
print(index_nei_cx_df)
```

**标签**: cx, index, 指数, nei, 指数数据

---

#### ak.index_li_cx

- **描述**: 财新指数-劳动力投入指数
- **数据源**: https://yun.ccxe.com.cn/indices/nei
- **使用限制**: 该接口返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `劳动力投入指数` (float64): -
- `变化值` (float64): -

**示例代码**:
```python
import akshare as ak

index_li_cx_df = ak.index_li_cx()
print(index_li_cx_df)
```

**标签**: li, cx, index, 指数, 指数数据

---

#### ak.index_ci_cx

- **描述**: 财新指数-资本投入指数
- **数据源**: https://yun.ccxe.com.cn/indices/nei
- **使用限制**: 该接口返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `资本投入指数` (float64): -
- `变化值` (float64): -

**示例代码**:
```python
import akshare as ak

index_ci_cx_df = ak.index_ci_cx()
print(index_ci_cx_df)
```

**标签**: cx, index, 指数, ci, 指数数据

---

#### ak.index_ti_cx

- **描述**: 财新指数-科技投入指数
- **数据源**: https://yun.ccxe.com.cn/indices/nei
- **使用限制**: 该接口返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `科技投入指数` (float64): -
- `变化值` (float64): -

**示例代码**:
```python
import akshare as ak

index_ti_cx_df = ak.index_ti_cx()
print(index_ti_cx_df)
```

**标签**: cx, index, 指数, ti, 指数数据

---

#### ak.index_neaw_cx

- **描述**: 财新指数-新经济行业入职平均工资水平
- **数据源**: https://yun.ccxe.com.cn/indices/nei
- **使用限制**: 该接口返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `新经济行业入职平均工资水平` (float64): -
- `变化值` (float64): -

**示例代码**:
```python
import akshare as ak

index_neaw_cx_df = ak.index_neaw_cx()
print(index_neaw_cx_df)
```

**标签**: neaw, cx, index, 指数, 指数数据

---

#### ak.index_awpr_cx

- **描述**: 财新指数-新经济入职工资溢价水平
- **数据源**: https://yun.ccxe.com.cn/indices/nei
- **使用限制**: 该接口返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `新经济入职工资溢价水平` (float64): -
- `变化值` (float64): -

**示例代码**:
```python
import akshare as ak

index_awpr_cx_df = ak.index_awpr_cx()
print(index_awpr_cx_df)
```

**标签**: cx, index, 指数, awpr, 指数数据

---

#### ak.index_cci_cx

- **描述**: 财新指数-大宗商品指数
- **数据源**: https://yun.ccxe.com.cn/indices/nei
- **使用限制**: 该接口返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `大宗商品指数` (float64): -
- `变化值` (float64): -

**示例代码**:
```python
import akshare as ak

index_cci_cx_df = ak.index_cci_cx()
print(index_cci_cx_df)
```

**标签**: cx, index, 指数, cci, 指数数据

---

#### ak.index_qli_cx

- **描述**: 财新指数-高质量因子
- **数据源**: https://yun.ccxe.com.cn/indices/qli
- **使用限制**: 该接口返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `高质量因子指数` (float64): -
- `变化幅度` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

index_qli_cx_df = ak.index_qli_cx()
print(index_qli_cx_df)
```

**标签**: cx, qli, index, 指数, 指数数据

---

#### ak.index_ai_cx

- **描述**: 财新指数-AI策略指数
- **数据源**: https://yun.ccxe.com.cn/indices/ai
- **使用限制**: 该接口返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `AI策略指数` (float64): -
- `变化幅度` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

index_ai_cx_df = ak.index_ai_cx()
print(index_ai_cx_df)
```

**标签**: cx, index, 指数, ai, 指数数据

---

#### ak.index_bei_cx

- **描述**: 财新指数-基石经济指数
- **数据源**: https://yun.ccxe.com.cn/indices/bei
- **使用限制**: 该接口返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `基石经济指数` (float64): -
- `变化幅度` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

index_bei_cx_df = ak.index_bei_cx()
print(index_bei_cx_df)
```

**标签**: bei, cx, index, 指数, 指数数据

---

#### ak.index_neei_cx

- **描述**: 财新指数-新动能指数
- **数据源**: https://yun.ccxe.com.cn/indices/neei
- **使用限制**: 该接口返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `新动能指数` (float64): -
- `变化幅度` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

index_neei_cx_df = ak.index_neei_cx()
print(index_neei_cx_df)
```

**标签**: cx, index, 指数, neei, 指数数据

---

#### ak.stock_zh_index_value_csindex

- **描述**: 中证指数-指数估值数据
- **数据源**: https://www.csindex.com.cn/zh-CN/indices/index-detail/H30374#/indices/family/detail?indexCode=H30374
- **使用限制**: 该接口返回指定的指数的估值数据, 该接口只能返回近期的数据

**输入参数**:
- `symbol` (str)*: symbol="H30374"; 指数代码

**输出字段**:
- `日期` (object): -
- `指数代码` (object): -
- `指数中文全称` (object): -
- `指数中文简称` (object): -
- `指数英文全称` (object): -
- `指数英文简称` (object): -
- `市盈率1` (float64): 注意: （总股本）P/E1
- `市盈率2` (float64): 注意: （计算用股本）P/E2
- `股息率1` (float64): 注意: （总股本）D/P1
- `股息率2` (float64): 注意: （计算用股本）D/P2

**示例代码**:
```python
import akshare as ak

stock_zh_index_value_csindex_df = ak.stock_zh_index_value_csindex(symbol="H30374")
print(stock_zh_index_value_csindex_df)
```

**标签**: csindex, zh, stock, index, 指数, value, 指数数据

---

#### ak.index_realtime_fund_sw

- **描述**: 申万宏源研究-申万指数-指数发布-基金指数-实时行情
- **数据源**: https://www.swsresearch.com/institute_sw/allIndex/releasedIndex
- **使用限制**: 该接口返回指定 symbol 的数据

**输入参数**:
- `symbol` (str)*: symbol="基础一级"; choice of {"基础一级", "基础二级", "基础三级", "特色指数"}

**输出字段**:
- `指数代码` (object): -
- `指数名称` (object): -
- `昨收盘` (float64): -
- `日涨跌幅` (float64): 注意单位: %
- `年涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

index_realtime_fund_sw_df = ak.index_realtime_fund_sw(symbol="基础一级")
print(index_realtime_fund_sw_df)
```

**标签**: 基金, index, 指数, sw, 实时, fund, 行情, 指数数据, realtime

---

#### ak.index_hist_fund_sw

- **描述**: 申万宏源研究-申万指数-指数发布-基金指数-历史行情
- **数据源**: https://www.swsresearch.com/institute_sw/allIndex/releasedIndex/fundDetail?code=807100
- **使用限制**: 该接口返回指定 symbol 的数据

**输入参数**:
- `symbol` (str)*: symbol="807200"; 基金指数代码
- `period` (str)*: period="day"; choice of {"day", "week", "month"}

**输出字段**:
- `日期` (object): -
- `收盘指数` (float64): -
- `开盘指数` (float64): -
- `最高指数` (float64): -
- `最低指数` (float64): -
- `涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

index_hist_fund_sw_df = ak.index_hist_fund_sw(symbol="807200", period="day")
print(index_hist_fund_sw_df)
```

**标签**: 基金, index, hist, 指数, 历史, sw, fund, 行情, 指数数据

---

#### ak.index_realtime_sw

- **描述**: 申万宏源研究-指数系列; 注意其中大类风格指数和金创指数的字段
- **数据源**: https://www.swsresearch.com/institute_sw/allIndex/releasedIndex
- **使用限制**: 该接口返回指定 symbol 的数据

**输入参数**:
- `symbol` (str)*: symbol="市场表征"; choice of {"市场表征", "一级行业", "二级行业", "风格指数", "大类风格指数", "金创指数"}

**输出字段**:
- `指数代码` (object): -
- `指数名称` (object): -
- `昨收盘` (float64): -
- `今开盘` (float64): -
- `最新价` (float64): -
- `成交额` (float64): 注意: 百万元
- `成交量` (float64): 注意: 百万股
- `最高价` (float64): -
- `最低价` (float64): -

**示例代码**:
```python
import akshare as ak

index_realtime_sw_df = ak.index_realtime_sw(symbol="市场表征")
print(index_realtime_sw_df)
```

**标签**: index, 指数, sw, 指数数据, realtime

---

#### ak.index_hist_sw

- **描述**: 申万宏源研究-指数发布-指数详情-指数历史数据
- **数据源**: https://www.swsresearch.com//institute_sw/allIndex/releasedIndex/releasedetail?code=801002&name=申万中小
- **使用限制**: 该接口返回指定 symbol 和 period 的数据

**输入参数**:
- `symbol` (str)*: symbol="801030"; 指数代码
- `period` (str)*: period="day"; choice of {"day", "week", "month"}

**输出字段**:
- `代码` (object): -
- `日期` (object): -
- `收盘` (float64): -
- `开盘` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `成交量` (float64): -
- `成交额` (float64): -

**示例代码**:
```python
import akshare as ak

index_hist_sw_df = ak.index_hist_sw(symbol="801193", period="day")
print(index_hist_sw_df)
```

**标签**: index, hist, 指数, 历史, sw, 指数数据

---

#### ak.index_min_sw

- **描述**: 申万宏源研究-指数发布-指数详情-指数分时数据
- **数据源**: https://www.swsresearch.com//institute_sw/allIndex/releasedIndex/releasedetail?code=801001&name=申万中小
- **使用限制**: 该接口返回指定 symbol 的数据

**输入参数**:
- `symbol` (str)*: symbol="801030"; 指数代码

**输出字段**:
- `代码` (object): -
- `名称` (object): -
- `价格` (float64): -
- `日期` (object): -
- `时间` (object): -

**示例代码**:
```python
import akshare as ak

index_min_sw_df = ak.index_min_sw(symbol="801001")
print(index_min_sw_df)
```

**标签**: index, 指数, sw, min, 指数数据

---

#### ak.index_component_sw

- **描述**: 申万宏源研究-指数发布-指数详情-成分股
- **数据源**: https://www.swsresearch.com//institute_sw/allIndex/releasedIndex/releasedetail?code=801001&name=申万中小
- **使用限制**: 该接口返回指定 symbol 的数据

**输入参数**:
- `symbol` (str)*: symbol="801001"; 指数代码

**输出字段**:
- `序号` (int64): -
- `证券代码` (object): -
- `证券名称` (object): -
- `最新权重` (float64): -
- `计入日期` (object): -

**示例代码**:
```python
import akshare as ak

index_component_sw_df = ak.index_component_sw(symbol="801001")
print(index_component_sw_df)
```

**标签**: component, index, 指数, sw, 指数数据

---

#### ak.index_analysis_daily_sw

- **描述**: 申万宏源研究-指数分析-日报表
- **数据源**: https://www.swsresearch.com//institute_sw/allIndex/analysisIndex
- **使用限制**: 该接口返回指定参数的数据

**输入参数**:
- `symbol` (str)*: symbol="市场表征"; choice of {"市场表征", "一级行业", "二级行业", "风格指数"}
- `start_date` (str)*: start_date="20221103"
- `end_date` (str)*: end_date="20221103"

**输出字段**:
- `指数代码` (object): -
- `指数名称` (object): -
- `发布日期` (object): -
- `收盘指数` (float64): -
- `成交量` (float64): 注意单位: 亿股
- `涨跌幅` (float64): 注意单位: %
- `换手率` (float64): 注意单位: %
- `市盈率` (float64): 注意单位: 倍
- `市净率` (float64): 注意单位: 倍
- `均价` (float64): 注意单位: 元
- `成交额占比` (float64): 注意单位: %
- `流通市值` (float64): 注意单位: 亿元
- `平均流通市值` (float64): 注意单位: 亿元
- `股息率` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

index_analysis_daily_sw_df = ak.index_analysis_daily_sw(symbol="市场表征", start_date="20241025", end_date="20241025")
print(index_analysis_daily_sw_df)
```

**标签**: index, 指数, analysis, daily, sw, 指数数据

---

#### ak.index_analysis_weekly_sw

- **描述**: 申万宏源研究-指数分析-周报表
- **数据源**: https://www.swsresearch.com//institute_sw/allIndex/analysisIndex
- **使用限制**: 该接口返回指定参数的数据

**输入参数**:
- `symbol` (str)*: symbol="市场表征"; choice of {"市场表征", "一级行业", "二级行业", "风格指数"}
- `date` (str)*: start_date="20221104"; 通过调用 ak.index_analysis_week_month_sw(date="week") 接口获取

**输出字段**:
- `指数代码` (object): -
- `指数名称` (object): -
- `发布日期` (object): -
- `收盘指数` (float64): -
- `成交量` (float64): 注意单位: 亿股
- `涨跌幅` (float64): 注意单位: %
- `换手率` (float64): 注意单位: %
- `市盈率` (float64): 注意单位: 倍
- `市净率` (float64): 注意单位: 倍
- `均价` (float64): 注意单位: 元
- `成交额占比` (float64): 注意单位: %
- `流通市值` (float64): 注意单位: 亿元
- `平均流通市值` (float64): 注意单位: 亿元
- `股息率` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

index_analysis_weekly_sw_df = ak.index_analysis_weekly_sw(symbol="市场表征", date="20241025")
print(index_analysis_weekly_sw_df)
```

**标签**: weekly, index, 指数, analysis, sw, 指数数据

---

#### ak.index_analysis_monthly_sw

- **描述**: 申万宏源研究-指数分析-月报表
- **数据源**: https://www.swsresearch.com/institute_sw/allIndex/analysisIndex
- **使用限制**: 该接口返回指定参数的数据

**输入参数**:
- `symbol` (str)*: symbol="市场表征"; choice of {"市场表征", "一级行业", "二级行业", "风格指数"}
- `date` (str)*: start_date="20221031"; 通过调用 ak.index_analysis_week_month_sw(date="month") 接口获取

**输出字段**:
- `指数代码` (object): -
- `指数名称` (object): -
- `发布日期` (object): -
- `收盘指数` (float64): -
- `成交量` (float64): 注意单位: 亿股
- `涨跌幅` (float64): 注意单位: %
- `换手率` (float64): 注意单位: %
- `市盈率` (float64): 注意单位: 倍
- `市净率` (float64): 注意单位: 倍
- `均价` (float64): 注意单位: 元
- `成交额占比` (float64): 注意单位: %
- `流通市值` (float64): 注意单位: 亿元
- `平均流通市值` (float64): 注意单位: 亿元
- `股息率` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

index_analysis_monthly_sw_df = ak.index_analysis_monthly_sw(symbol="市场表征", date="20240930")
print(index_analysis_monthly_sw_df)
```

**标签**: monthly, index, 指数, analysis, sw, 指数数据

---

#### ak.index_news_sentiment_scope

- **描述**: 数库-A股新闻情绪指数
- **数据源**: https://www.chinascope.com/reasearch.html
- **使用限制**: 该接口返回近一年的 A 股新闻情绪指数数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `市场情绪指数` (float64): -
- `沪深300指数` (float64): -

**示例代码**:
```python
import akshare as ak

index_news_sentiment_scope_df = ak.index_news_sentiment_scope()
print(index_news_sentiment_scope_df)
```

**标签**: index, 指数数据, A股, 指数, news, scope, sentiment

---

### 数字货币数据 (5 个API)

#### ak.currency_latest

- **描述**: 货币报价最新数据
- **数据源**: https://currencyscoop.com/
- **使用限制**: 单次返回指定货币的最新报价数据

**输入参数**:
- `base` (str)*: base="USD"
- `symbols` (str)*: symbols=""; 默认返回全部, 可以在此处设置 symbols="AUD", 则返回 AUD 的数据; 可以在此处设置 symbols: str = "AUD,CNY", 则返回 AUD 和 CNY 的数据
- `api_key` (str)*: api_key="此处输入 API";

**输出字段**:
- `currency` (object): 货币代码
- `date` (datetime64[ns, UTC]): 日期时间-注意时区
- `base` (object): 货币
- `rates` (float64): 比率

**示例代码**:
```python
import akshare as ak

currency_latest_df = ak.currency_latest(base="USD", symbols="", api_key="此处输入 API")
print(currency_latest_df)
```

**标签**: 数字货币数据, latest, currency

---

#### ak.currency_history

- **描述**: 货币报价历史数据
- **数据源**: https://currencyscoop.com/
- **使用限制**: 单次返回指定货币在指定交易日的报价历史数据-免费账号每月限量访问 5000 次

**输入参数**:
- `base` (str)*: base="USD"
- `date` (str)*: date="2023-02-03"
- `symbols` (str)*: symbols=""; 默认返回全部, 可以在此处设置 symbols="AUD", 则返回 AUD 的数据; 可以在此处设置 symbols: str = "AUD,CNY", 则返回 AUD 和 CNY 的数据
- `api_key` (str)*: api_key="此处输入 API";

**输出字段**:
- `currency` (object): 货币代码
- `date` (object): 日期
- `base` (float64): 货币
- `rates` (float64): 比率

**示例代码**:
```python
import akshare as ak

currency_history_df = ak.currency_history(base="USD", date="2023-02-03", symbols="", api_key="此处输入 API")
print(currency_history_df)
```

**标签**: 数字货币数据, history, 历史, currency

---

#### ak.currency_time_series

- **描述**: 货币报价时间序列数据
- **数据源**: https://currencyscoop.com/
- **使用限制**: 单次返回指定货币在指定交易日到另一指定交易日的报价数据

**输入参数**:
- `base` (str)*: base="USD"
- `start_date` (str)*: start_date="2023-02-03"
- `end_date` (str)*: end_date="2023-03-04"
- `symbols` (str)*: symbols=""; 默认返回全部, 可以在此处设置 symbols="AUD", 则返回 AUD 的数据; 可以在此处设置 symbols: str = "AUD,CNY", 则返回 AUD 和 CNY 的数据
- `api_key` (str)*: api_key="此处输入 API";

**输出字段**:
- `date` (object): 日期
- `...` (float64): 货币价格数据

**示例代码**:
```python
import akshare as ak

currency_time_series_df = ak.currency_time_series(base="USD", start_date="2023-02-03", end_date="2023-03-04", symbols="", api_key="此处输入 API")
print(currency_time_series_df)
```

**标签**: series, 数字货币数据, time, currency

---

#### ak.currency_currencies

- **描述**: 所有货币的基础信息
- **数据源**: https://currencyscoop.com/
- **使用限制**: 单次返回指定所有货币基础信息

**输入参数**:
- `c_type` (str)*: c_type="fiat"
- `api_key` (str)*: api_key="此处输入 API";

**输出字段**:
- `id` (int64): -
- `name` (object): -
- `short_code` (object): -
- `code` (object): -
- `precision` (int64): -
- `subunit` (int64): -
- `symbol` (object): -
- `symbol_first` (bool): -
- `decimal_mark` (object): -
- `thousands_separator` (object): -

**示例代码**:
```python
import akshare as ak

currency_currencies_df = ak.currency_currencies(c_type="fiat", api_key="此处输入 API")
print(currency_currencies_df)
```

**标签**: currencies, 数字货币数据, currency

---

#### ak.currency_convert

- **描述**: 指定货币对指定货币数量的转换后价格
- **数据源**: https://currencyscoop.com/
- **使用限制**: 单次返回指定货币对的转换后价格

**输入参数**:
- `base` (str)*: base="USD"; 基础货币
- `to` (str)*: to="CNY"; 需要转换到的货币
- `amount` (str)*: amount="10000"; 转换量
- `api_key` (str)*: api_key="此处输入 API";

**输出字段**:
- `item` (object): -
- `value` (object): -

**示例代码**:
```python
import akshare as ak

currency_convert_df = ak.currency_convert(base="USD", to="CNY", amount="10000", api_key="此处输入 API")
print(currency_convert_df)
```

**标签**: 数字货币数据, convert, currency

---

### 期权数据 (39 个API)

#### ak.option_finance_board

- **描述**: 上海证券交易所、深圳证券交易所、中国金融期货交易所的金融期权行情数据
- **数据源**: 1. http://www.sse.com.cn/assortment/options/price/
- **使用限制**: 单次返回当前交易日指定合约期权行情数据

**输入参数**:
- `symbol` (str)*: symbol="华泰柏瑞沪深300ETF期权"; 合约名称: **期权基础信息-金融期权**
- `end_month` (str)*: end_month="2306"; 合约到期月份: 2023 年 6 月, 只能获取近期合约的数据

**输出字段**:
- `日期` (object): 日期时间
- `合约交易代码` (object): 
- `当前价` (float64): 
- `涨跌幅` (float64): 
- `前结价` (float64): 
- `行权价` (float64): 
- `数量` (int64): 当前总的合约数量

**示例代码**:
```python
import akshare as ak

option_finance_board_df = ak.option_finance_board(symbol="华夏上证50ETF期权", end_month="2212")
print(option_finance_board_df)
```

**标签**: 期权数据, 行情, board, option, finance, 期货

---

#### ak.option_risk_indicator_sse

- **描述**: 上海证券交易所-产品-股票期权-期权风险指标数据
- **数据源**: http://www.sse.com.cn/assortment/options/risk/
- **使用限制**: 单次返回指定 date 的数据

**输入参数**:
- `date` (str)*: date="20240626"; 交易日; 从 20150209 开始

**输出字段**:
- `TRADE_DATE` (object): -
- `SECURITY_ID` (object): -
- `CONTRACT_ID` (object): -
- `CONTRACT_SYMBOL` (object): -
- `DELTA_VALUE` (float64): -
- `THETA_VALUE` (float64): -
- `GAMMA_VALUE` (float64): -
- `VEGA_VALUE` (float64): -
- `RHO_VALUE` (float64): -
- `IMPLC_VOLATLTY` (float64): -

**示例代码**:
```python
import akshare as ak

option_risk_indicator_sse_df = ak.option_risk_indicator_sse(date="20240626")
print(option_risk_indicator_sse_df)
```

**标签**: sse, indicator, 期权数据, option, 股票, risk

---

#### ak.option_daily_stats_sse

- **描述**: 上海证券交易所-产品-股票期权-每日统计
- **数据源**: http://www.sse.com.cn/assortment/options/date/
- **使用限制**: 单次返回指定 date 的数据

**输入参数**:
- `date` (str)*: date="20240626"; 交易日

**输出字段**:
- `合约标的代码` (object): -
- `合约标的名称` (object): -
- `合约数量` (int64): -
- `总成交额` (int64): 注意单位: 万元
- `总成交量` (int64): 注意单位: 张
- `认购成交量` (int64): 注意单位: 张
- `认沽成交量` (int64): 注意单位: 张
- `认沽/认购` (float64): 注意单位: %
- `未平仓合约总数` (int64): -
- `未平仓认购合约数` (floaint64t64): -
- `未平仓认沽合约数` (int64): -

**示例代码**:
```python
import akshare as ak

option_daily_stats_sse_df = ak.option_daily_stats_sse(date="20240626")
print(option_daily_stats_sse_df)
```

**标签**: sse, 期权数据, stats, option, daily, 股票

---

#### ak.option_daily_stats_szse

- **描述**: 深圳证券交易所-市场数据-期权数据-日度概况
- **数据源**: https://investor.szse.cn/market/option/day/index.html
- **使用限制**: 单次返回指定 date 的数据

**输入参数**:
- `date` (str)*: date="20240626"; 交易日

**输出字段**:
- `合约标的代码` (object): -
- `合约标的名称` (object): -
- `成交量` (int64): 注意单位: 张
- `认购成交量` (int64): 注意单位: 张
- `认沽成交量` (int64): 注意单位: 张
- `认沽/认购持仓比` (float64): 注意单位: %
- `未平仓合约总数` (int64): 注意单位: 张
- `未平仓认购合约数` (int64): 注意单位: 张
- `未平仓认沽合约数` (int64): 注意单位: 张
- `交易日` (object): -

**示例代码**:
```python
import akshare as ak

option_daily_stats_szse_df = ak.option_daily_stats_szse(date="20240626")
print(option_daily_stats_szse_df)
```

**标签**: 期权数据, stats, option, szse, daily

---

#### ak.option_cffex_sz50_list_sina

- **描述**: 中金所-上证50指数-所有合约, 返回的第一个合约为主力合约
- **数据源**: https://stock.finance.sina.com.cn/futures/view/optionsCffexDP.php/ho/cffex
- **使用限制**: 单次返回所有合约

**输入参数**:
- `-` (-): -

**输出字段**:
- `-` (-): -

**示例代码**:
```python
import akshare as ak

option_cffex_sz50_list_sina_df = ak.option_cffex_sz50_list_sina()
print(option_cffex_sz50_list_sina_df)
```

**标签**: 期权数据, sz50, option, 指数, list, sina, cffex

---

#### ak.option_cffex_hs300_list_sina

- **描述**: 中金所-沪深300指数-所有合约, 返回的第一个合约为主力合约
- **数据源**: https://stock.finance.sina.com.cn/futures/view/optionsCffexDP.php
- **使用限制**: 单次返回所有合约

**输入参数**:
- `-` (-): -

**输出字段**:
- `-` (-): -

**示例代码**:
```python
import akshare as ak

option_cffex_hs300_list_sina_df = ak.option_cffex_hs300_list_sina()
print(option_cffex_hs300_list_sina_df)
```

**标签**: hs300, 期权数据, option, 指数, list, sina, cffex

---

#### ak.option_cffex_zz1000_list_sina

- **描述**: 中金所-中证1000指数-所有合约, 返回的第一个合约为主力合约
- **数据源**: https://stock.finance.sina.com.cn/futures/view/optionsCffexDP.php
- **使用限制**: 单次返回所有合约

**输入参数**:
- `-` (-): -

**输出字段**:
- `-` (-): -

**示例代码**:
```python
import akshare as ak

option_cffex_zz1000_list_sina_df = ak.option_cffex_zz1000_list_sina()
print(option_cffex_zz1000_list_sina_df)
```

**标签**: zz1000, 期权数据, option, 指数, list, sina, cffex

---

#### ak.option_cffex_sz50_spot_sina

- **描述**: 新浪财经-中金所-上证50指数-指定合约-实时行情
- **数据源**: https://stock.finance.sina.com.cn/futures/view/optionsCffexDP.php/ho/cffex
- **使用限制**: 单次返回指定合约的实时行情

**输入参数**:
- `symbol` (str)*: symbol="ho2303"

**输出字段**:
- `看涨合约-买量` (int64): -
- `看涨合约-买价` (float64): -
- `看涨合约-最新价` (float64): -
- `看涨合约-卖价` (float): -
- `看涨合约-卖量` (int64): -
- `看涨合约-持仓量` (int64): -
- `看涨合约-涨跌` (float64): -
- `行权价` (int64): -
- `看涨合约-标识` (object): 看涨合约代码
- `看跌合约-买量` (int64): -
- `看跌合约-买价` (float64): -
- `看跌合约-最新价` (float64): -
- `看跌合约-卖价` (float64): -
- `看跌合约-卖量` (int64): -
- `看跌合约-持仓量` (int64): -
- `看跌合约-涨跌` (float64): -
- `看跌合约-标识` (object): 看跌合约代码

**示例代码**:
```python
import akshare as ak

option_cffex_sz50_spot_sina_df = ak.option_cffex_sz50_spot_sina(symbol="ho2303")
print(option_cffex_sz50_spot_sina_df)
```

**标签**: 期权数据, sz50, option, 指数, spot, sina, cffex, 行情, 实时

---

#### ak.option_cffex_hs300_spot_sina

- **描述**: 新浪财经-中金所-沪深300指数-指定合约-实时行情
- **数据源**: https://stock.finance.sina.com.cn/futures/view/optionsCffexDP.php
- **使用限制**: 单次返回指定合约的实时行情

**输入参数**:
- `symbol` (str)*: symbol="io2104"

**输出字段**:
- `看涨合约-买量` (int64): -
- `看涨合约-买价` (float64): -
- `看涨合约-最新价` (float64): -
- `看涨合约-卖价` (float): -
- `看涨合约-卖量` (int64): -
- `看涨合约-持仓量` (int64): -
- `看涨合约-涨跌` (float64): -
- `行权价` (int64): -
- `看涨合约-标识` (object): 看涨合约代码
- `看跌合约-买量` (int64): -
- `看跌合约-买价` (float64): -
- `看跌合约-最新价` (float64): -
- `看跌合约-卖价` (float64): -
- `看跌合约-卖量` (int64): -
- `看跌合约-持仓量` (int64): -
- `看跌合约-涨跌` (float64): -
- `看跌合约-标识` (object): 看跌合约代码

**示例代码**:
```python
import akshare as ak

option_cffex_hs300_spot_sina_df = ak.option_cffex_hs300_spot_sina(symbol="io2104")
print(option_cffex_hs300_spot_sina_df)
```

**标签**: hs300, 期权数据, option, 指数, spot, sina, cffex, 行情, 实时

---

#### ak.option_cffex_zz1000_spot_sina

- **描述**: 新浪财经-中金所-中证1000指数-指定合约-实时行情
- **数据源**: https://stock.finance.sina.com.cn/futures/view/optionsCffexDP.php
- **使用限制**: 单次返回指定合约的实时行情

**输入参数**:
- `symbol` (str)*: symbol="mo2208"

**输出字段**:
- `看涨合约-买量` (int64): -
- `看涨合约-买价` (float64): -
- `看涨合约-最新价` (float64): -
- `看涨合约-卖价` (float): -
- `看涨合约-卖量` (int64): -
- `看涨合约-持仓量` (int64): -
- `看涨合约-涨跌` (float64): -
- `行权价` (int64): -
- `看涨合约-标识` (object): 看涨合约代码
- `看跌合约-买量` (int64): -
- `看跌合约-买价` (float64): -
- `看跌合约-最新价` (float64): -
- `看跌合约-卖价` (float64): -
- `看跌合约-卖量` (int64): -
- `看跌合约-持仓量` (int64): -
- `看跌合约-涨跌` (float64): -
- `看跌合约-标识` (object): 看跌合约代码

**示例代码**:
```python
import akshare as ak

option_cffex_zz1000_spot_sina_df = ak.option_cffex_zz1000_spot_sina(symbol="mo2208")
print(option_cffex_zz1000_spot_sina_df)
```

**标签**: zz1000, 期权数据, option, 指数, spot, sina, cffex, 行情, 实时

---

#### ak.option_cffex_sz50_daily_sina

- **描述**: 中金所-上证50指数-指定合约-日频行情
- **数据源**: https://stock.finance.sina.com.cn/futures/view/optionsCffexDP.php/ho/cffex
- **使用限制**: 单次返回指定合约的日频行情

**输入参数**:
- `symbol` (str)*: symbol="ho2303P2350"; 具体合约代码(包括看涨和看跌标识), 可以通过 ak.option_cffex_sz50_spot_sina 中的 call-标识 获取

**输出字段**:
- `date` (object): -
- `open` (float64): -
- `high` (float64): -
- `low` (float64): -
- `close` (float64): -
- `volume` (int64): -

**示例代码**:
```python
import akshare as ak

option_cffex_sz50_daily_sina_df = ak.option_cffex_sz50_daily_sina(symbol="ho2303P2350")
print(option_cffex_sz50_daily_sina_df)
```

**标签**: 期权数据, sz50, option, 指数, daily, sina, cffex, 行情

---

#### ak.option_cffex_hs300_daily_sina

- **描述**: 中金所-沪深300指数-指定合约-日频行情
- **数据源**: https://stock.finance.sina.com.cn/futures/view/optionsCffexDP.php
- **使用限制**: 单次返回指定合约的日频行情

**输入参数**:
- `symbol` (str)*: symbol="io2202P4350"; 具体合约代码(包括看涨和看跌标识), 可以通过 ak.option_cffex_hs300_spot_sina 中的 call-标识 获取

**输出字段**:
- `date` (object): -
- `open` (float64): -
- `high` (float64): -
- `low` (float64): -
- `close` (float64): -
- `volume` (int64): -

**示例代码**:
```python
import akshare as ak

option_cffex_hs300_daily_sina_df = ak.option_cffex_hs300_daily_sina(symbol="io2004C4450")
print(option_cffex_hs300_daily_sina_df)
```

**标签**: hs300, 期权数据, option, 指数, daily, sina, cffex, 行情

---

#### ak.option_cffex_zz1000_daily_sina

- **描述**: 中金所-中证1000指数-指定合约-日频行情
- **数据源**: https://stock.finance.sina.com.cn/futures/view/optionsCffexDP.php
- **使用限制**: 单次返回指定合约的日频行情

**输入参数**:
- `symbol` (str)*: symbol="mo2208P6200"; 具体合约代码(包括看涨和看跌标识), 可以通过 ak.option_cffex_zz1000_spot_sina 中的 call-标识 获取

**输出字段**:
- `date` (object): -
- `open` (float64): -
- `high` (float64): -
- `low` (float64): -
- `close` (float64): -
- `volume` (int64): -

**示例代码**:
```python
import akshare as ak

option_cffex_zz1000_daily_sina_df = ak.option_cffex_zz1000_daily_sina(symbol="mo2208P6200")
print(option_cffex_zz1000_daily_sina_df)
```

**标签**: zz1000, 期权数据, option, 指数, daily, sina, cffex, 行情

---

#### ak.option_sse_list_sina

- **描述**: 获取期权-上交所-50ETF-合约到期月份列表
- **数据源**: https://stock.finance.sina.com.cn/futures/view/optionsCffexDP.php
- **使用限制**: 单次返回指定品种的到期月份列表

**输入参数**:
- `symbol` (str)*: symbol="50ETF"; "50ETF" or "300ETF"
- `exchange` (str)*: exchange="null"

**输出字段**:
- `-` (-): -

**示例代码**:
```python
import akshare as ak

option_sse_list_sina_df = ak.option_sse_list_sina(symbol="50ETF", exchange="null")
print(option_sse_list_sina_df)
```

**标签**: sse, ETF, 期权数据, option, list, sina

---

#### ak.option_sse_expire_day_sina

- **描述**: 获取指定到期月份指定品种的剩余到期时间
- **数据源**: https://stock.finance.sina.com.cn/futures/view/optionsCffexDP.php
- **使用限制**: 单次返回指定品种的品种的剩余到期时间

**输入参数**:
- `trade_date` (str)*: trade_date="202002";
- `symbol` (str)*: symbol="50ETF"; "50ETF" or "300ETF"
- `exchange` (str)*: exchange="null"

**输出字段**:
- `-` (-): -

**示例代码**:
```python
import akshare as ak

option_sse_expire_day_sina_df = ak.option_sse_expire_day_sina(trade_date="202002", symbol="50ETF", exchange="null")
print(option_sse_expire_day_sina_df)
```

**标签**: expire, sse, 期权数据, option, day, sina

---

#### ak.option_sse_codes_sina

- **描述**: 新浪期权-看涨看跌合约合约的代码
- **数据源**: https://stock.finance.sina.com.cn/futures/view/optionsCffexDP.php
- **使用限制**: 单次返回指定 symbol 合约的代码

**输入参数**:
- `symbol` (str)*: symbol="看涨期权"; choice of {"看涨期权", "看跌期权"}
- `trade_date` (str)*: trade_date="202002";
- `underlying` (str)*: underlying="510300"

**输出字段**:
- `序号` (int64): -
- `期权代码` (object): -

**示例代码**:
```python
import akshare as ak

option_sse_codes_sina_df = ak.option_sse_codes_sina(trade_date="202002", underlying="510300")
print(option_sse_codes_sina_df)
```

**标签**: sse, 期权数据, option, codes, sina

---

#### ak.option_sse_spot_price_sina

- **描述**: 期权实时数据
- **数据源**: https://stock.finance.sina.com.cn/futures/view/optionsCffexDP.php
- **使用限制**: 单次返回期权实时数据

**输入参数**:
- `symbol` (str)*: symbol="10002273"

**输出字段**:
- `字段` (str): -
- `值` (str): -

**示例代码**:
```python
import akshare as ak

option_sse_spot_price_sina_df = ak.option_sse_spot_price_sina(symbol="10002273")
print(option_sse_spot_price_sina_df)
```

**标签**: sse, 期权数据, option, price, spot, sina, 实时

---

#### ak.option_sse_underlying_spot_price_sina

- **描述**: 获取期权标的物的实时数据
- **数据源**: https://stock.finance.sina.com.cn/futures/view/optionsCffexDP.php
- **使用限制**: 单次返回期权标的物的实时数据

**输入参数**:
- `symbol` (str)*: symbol="sh510300"

**输出字段**:
- `字段` (object): -
- `值` (object): -

**示例代码**:
```python
import akshare as ak

option_sse_underlying_spot_price_sina_df = ak.option_sse_underlying_spot_price_sina(symbol="sh510300")
print(option_sse_underlying_spot_price_sina_df)
```

**标签**: sse, 期权数据, option, price, spot, sina, underlying, 实时

---

#### ak.option_sse_greeks_sina

- **描述**: 新浪财经-期权希腊字母信息表
- **数据源**: https://stock.finance.sina.com.cn/futures/view/optionsCffexDP.php
- **使用限制**: 单次返回当前交易日的期权希腊字母信息表

**输入参数**:
- `symbol` (str)*: symbol="10002273"

**输出字段**:
- `字段` (object): -
- `值` (object): -

**示例代码**:
```python
import akshare as ak

option_sse_greeks_sina_df = ak.option_sse_greeks_sina(symbol="10002273")
print(option_sse_greeks_sina_df)
```

**标签**: greeks, sse, 期权数据, option, sina

---

#### ak.option_sse_minute_sina

- **描述**: 期权行情分钟数据, 只能返还当天的分钟数据
- **数据源**: https://stock.finance.sina.com.cn/futures/view/optionsCffexDP.php
- **使用限制**: 单次返回期权行情分钟数据

**输入参数**:
- `symbol` (str)*: symbol="10002273"

**输出字段**:
- `日期` (object): 当前交易日
- `时间` (object): -
- `价格` (float64): -
- `成交` (int64): -
- `持仓` (int64): -
- `均价` (float64): -

**示例代码**:
```python
import akshare as ak

option_sse_minute_sina_df = ak.option_sse_minute_sina(symbol="10003720")
print(option_sse_minute_sina_df)
```

**标签**: sse, 期权数据, minute, option, sina, 行情

---

#### ak.option_sse_daily_sina

- **描述**: 期权行情日数据
- **数据源**: https://stock.finance.sina.com.cn/futures/view/optionsCffexDP.php
- **使用限制**: 单次返回期权行情日数据

**输入参数**:
- `symbol` (str)*: symbol="10002273"

**输出字段**:
- `时间` (object): -
- `开盘` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `收盘` (float64): -
- `成交` (int64): -

**示例代码**:
```python
import akshare as ak

option_sse_daily_sina_df = ak.option_sse_daily_sina(symbol="10002273")
print(option_sse_daily_sina_df)
```

**标签**: sse, 期权数据, option, daily, sina, 行情

---

#### ak.option_finance_minute_sina

- **描述**: 新浪财经-金融期权-股票期权分时行情数据
- **数据源**: https://stock.finance.sina.com.cn/option/quotes.html
- **使用限制**: 单次返回指定期权的分时行情数据

**输入参数**:
- `symbol` (str)*: symbol="10002530"; 通过 **ak.option_sse_codes_sina()** 获取

**输出字段**:
- `date` (object): -
- `time` (object): -
- `price` (float64): -
- `average_price` (float64): -
- `volume` (int64): -

**示例代码**:
```python
import akshare as ak

option_finance_minute_sina_df = ak.option_finance_minute_sina(symbol="10002415")
print(option_finance_minute_sina_df)
```

**标签**: 期权数据, minute, 行情, option, sina, finance, 股票

---

#### ak.option_minute_em

- **描述**: 东方财富网-行情中心-期权市场-分时行情
- **数据源**: https://wap.eastmoney.com/quote/stock/151.cu2404P61000.html
- **使用限制**: 单次返回指定 symbol 的分时行情数据; 只能获取近期合约的数据

**输入参数**:
- `symbol` (str)*: symbol="MO2402-C-5400"; 通过 **ak.option_current_em()** 获取

**输出字段**:
- `time` (object): -
- `close` (int64): -
- `high` (int64): -
- `low` (int64): -
- `volume` (int64): 注意单位: 手
- `amount` (int64): -

**示例代码**:
```python
import akshare as ak

option_minute_em_df = ak.option_minute_em(symbol="MO2402-C-5400")
print(option_minute_em_df)
```

**标签**: 期权数据, minute, 行情, option, em

---

#### ak.option_current_em

- **描述**: 东方财富网-行情中心-期权市场
- **数据源**: https://quote.eastmoney.com/center/qqsc.html
- **使用限制**: 单次返回全部合约的实时行情

**输入参数**:
- `-` (-): -

**输出字段**:
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌额` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `成交量` (float64): -
- `成交额` (float64): -
- `持仓量` (float64): -
- `行权价` (float64): -
- `剩余日` (float64): -
- `日增` (float64): -
- `昨结` (float64): -
- `今开` (float64): -
- `市场标识` (int64): -

**示例代码**:
```python
import akshare as ak

option_current_em_df = ak.option_current_em()
print(option_current_em_df)
```

**标签**: 期权数据, 行情, option, current, em

---

#### ak.option_lhb_em

- **描述**: 东方财富网-数据中心-期货期权-期权龙虎榜单-金融期权
- **数据源**: https://data.eastmoney.com/other/qqlhb.html
- **使用限制**: 单次返回指定 symbol, indicator 和 trade_date 的所有数据

**输入参数**:
- `symbol` (str)*: symbol="510050"; choice of {"510050", "510300", "159919"}
- `indicator` (str)*: indicator="期权交易情况-认沽交易量"; choice of {"期权交易情况-认沽交易量","期权持仓情况-认沽持仓量", "期权交易情况-认购交易量", "期权持仓情况-认购持仓量"}
- `trade_date` (str)*: trade_date="20220121"

**输出字段**:
- `交易类型` (object): -
- `交易日期` (object): -
- `证券代码` (object): -
- `标的名称` (object): -
- `名次` (float64): -
- `机构` (object): -
- `XX量` (float64): 注意: 根据 indicator 而变化
- `增减` (float64): -
- `净XX量` (float64): 注意: 根据 indicator 而变化
- `占总交易量比例` (float64): -

**示例代码**:
```python
import akshare as ak

option_lhb_em_df = ak.option_lhb_em(symbol="510300", indicator="期权持仓情况-认沽持仓量", trade_date="20220121")
print(option_lhb_em_df)
```

**标签**: 期权数据, option, 期货, lhb, em

---

#### ak.option_value_analysis_em

- **描述**: 东方财富网-数据中心-特色数据-期权价值分析
- **数据源**: https://data.eastmoney.com/other/valueAnal.html
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `期权代码` (object): -
- `期权名称` (object): -
- `最新价` (float64): -
- `时间价值` (float64): 注意: 指在期权剩余有效期内，合约标的价格变动有利于期权权利方的可能性。时间价值和内在价值共同构成期权的总价值。
- `内在价值` (float64): 注意: 指假如期权立即履行时该期权的价值，只能为正数或者为零。内在价值与时间价值共同构成期权的总价值。
- `隐含波动率` (float64): 注意: 指期权市场投资者在进行期权交易时对未来波动率的认识，且该认识已反映在期权的定价过程中。
- `理论价格` (float64): 注意: 采用 Black-Scholes 期权定价模型，推导出的期权理论价格。
- `标的名称` (object): -
- `标的最新价` (float64): -
- `标的近一年波动率` (float64): 注意: 指一种衡量股票价格变化剧烈程度的指标，一般用百分数表示。股价波动率与认购期权、认沽期权价值均为正相关关系。
- `到期日` (object): -

**示例代码**:
```python
import akshare as ak

option_value_analysis_em_df = ak.option_value_analysis_em()
print(option_value_analysis_em_df)
```

**标签**: 期权数据, option, analysis, value, em

---

#### ak.option_risk_analysis_em

- **描述**: 东方财富网-数据中心-特色数据-期权风险分析
- **数据源**: https://data.eastmoney.com/other/riskanal.html
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `期权代码` (object): -
- `期权名称` (object): -
- `最新价` (float64): -
- `涨跌幅` (float64): 注意单位: %;
- `杠杆比率` (float64): 注意: 杠杆比率=标价价格÷期权价格，杠杆反映投资标的相对投资期权的成本比例。
- `实际杠杆比率` (float64): 注意: 实际杠杆比率=对冲值×杠杆比率，透过实际杠杆比率，投资者可知道当标的涨跌1%时，期权的理论价格会变动多少个百分点。
- `Delta` (float64): 注意: 指期权标的股票价格变化对期权价格的影响程度。Delta=期权价格变化/期权标的股票价格变化。股票价格与认购期权价值为正相关关系，与认沽期权价值为负相关关系。
- `Gamma` (float64): 注意: 指期权标的股票价格变化对Delta值的影响程度。Gamma=Delta的变化／期权标的股票价格变化。
- `Vega` (float64): 注意: 指合约标的证券价格波动率变化对期权价值的影响程度。Vega=期权价值变化/波动率的变化。波动率与认购、认沽期权价值均为正相关关系。
- `Rho` (float64): 注意: 指无风险利率变化对期权价格的影响程度。Rho=期权价格的变化／无风险利率的变化。市场无风险利率与认购期权价值为正相关，与认沽期权为负相关。
- `Theta` (float64): 注意: 指到期时间变化对期权价值的影响程度。Theta=期权价值变化/到期时间变化。到期期限与认购、认沽期权价值均为正相关关系。
- `到期日` (object): -

**示例代码**:
```python
import akshare as ak

option_risk_analysis_em_df = ak.option_risk_analysis_em()
print(option_risk_analysis_em_df)
```

**标签**: 期权数据, option, analysis, em, risk

---

#### ak.option_premium_analysis_em

- **描述**: 东方财富网-数据中心-特色数据-期权折溢价
- **数据源**: https://data.eastmoney.com/other/premium.html
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `期权代码` (object): -
- `期权名称` (object): -
- `最新价` (float64): -
- `涨跌幅` (float64): 注意单位: %;
- `行权价` (float64): -
- `折溢价率` (float64): 注意: 折溢价反映的是投资者以现价买入某期权并持有至到期时，标的需要上升或下跌多少才能使这笔投资保本。
- `标的名称` (object): -
- `标的最新价` (float64): -
- `标的涨跌幅` (float64): -
- `盈亏平衡价` (float64): 注意: 指期权投资者实现投资收益为零时标的证券的价格。
- `到期日` (object): -

**示例代码**:
```python
import akshare as ak

option_premium_analysis_em_df = ak.option_premium_analysis_em()
print(option_premium_analysis_em_df)
```

**标签**: premium, 期权数据, option, analysis, em

---

#### ak.option_commodity_contract_sina

- **描述**: 新浪财经-商品期权当前在交易的合约
- **数据源**: https://stock.finance.sina.com.cn/futures/view/optionsDP.php
- **使用限制**: 单次返回指定 symbol 的所有合约数据

**输入参数**:
- `symbol` (str)*: symbol="玉米期权"

**输出字段**:
- `序号` (str): -
- `合约` (str): -

**示例代码**:
```python
import akshare as ak

option_commodity_contract_sina_df = ak.option_commodity_contract_sina(symbol="黄金期权")
print(option_commodity_contract_sina_df)
```

**标签**: 期权数据, option, commodity, contract, sina

---

#### ak.option_commodity_contract_table_sina

- **描述**: 新浪财经-商品期权的 T 型报价表
- **数据源**: https://stock.finance.sina.com.cn/futures/view/optionsDP.php
- **使用限制**: 单次返回指定 symbol 和 contract 的所有数据

**输入参数**:
- `symbol` (str)*: symbol="玉米期权"
- `contract` (str)*: contract="au2204"; 可以通过 ak.option_commodity_contract_sina() 接口获取

**输出字段**:
- `看涨合约-买量` (int64): -
- `看涨合约-买价` (float64): -
- `看涨合约-最新价` (float64): -
- `看涨合约-卖价` (float): -
- `看涨合约-卖量` (int64): -
- `看涨合约-持仓量` (int64): -
- `看涨合约-涨跌` (float64): -
- `行权价` (int64): -
- `看涨合约-看涨期权合约` (object): 看涨合约代码
- `看跌合约-买量` (int64): -
- `看跌合约-买价` (float64): -
- `看跌合约-最新价` (float64): -
- `看跌合约-卖价` (float64): -
- `看跌合约-卖量` (int64): -
- `看跌合约-持仓量` (int64): -
- `看跌合约-涨跌` (float64): -
- `看跌合约-看跌期权合约` (object): 看跌合约代码

**示例代码**:
```python
import akshare as ak

option_commodity_contract_table_sina_df = ak.option_commodity_contract_table_sina(symbol="动力煤期权", contract="zc2103")
print(option_commodity_contract_table_sina_df)
```

**标签**: 期权数据, option, commodity, table, contract, sina

---

#### ak.option_commodity_hist_sina

- **描述**: 新浪财经-商品期权的历史行情数据-日频率
- **数据源**: https://stock.finance.sina.com.cn/futures/view/optionsDP.php
- **使用限制**: 单次返回指定合约的历史行情数据

**输入参数**:
- `symbol` (str)*: symbol="au2012C328"; 可以通过 ak.option_commodity_contract_table_sina() 获取具体合约代码

**输出字段**:
- `date` (object): -
- `open` (float64): -
- `high` (float64): -
- `low` (float64): -
- `close` (float64): -
- `volume` (int64): -

**示例代码**:
```python
import akshare as ak

option_commodity_hist_sina_df = ak.option_commodity_hist_sina(symbol="au2012C328")
print(option_commodity_hist_sina_df)
```

**标签**: 期权数据, option, commodity, 历史, hist, sina, 行情

---

#### ak.option_comm_info

- **描述**: 九期网-商品期权手续费数据
- **数据源**: https://www.9qihuo.com/qiquanshouxufei
- **使用限制**: 单次返回指定 symbol 的所有数据

**输入参数**:
- `symbol` (str)*: symbol="工业硅期权"; 可以通过 ak.option_comm_symbol() 所有 symbol

**输出字段**:
- `期权品种` (object): -
- `现价` (int64): -
- `涨/跌停板` (object): -
- `成交量` (int64): -
- `类型` (object): -
- `权利金` (object): -
- `开仓` (object): -
- `平昨` (object): -
- `平今` (object): -
- `行权` (object): -
- `每跳毛利/元` (int64): -
- `手续费(开+平)` (object): -
- `每跳净利/元` (int64): -
- `备注` (object): -
- `交易所` (object): -
- `手续费更新时间` (object): -
- `价格更新时间` (object): -

**示例代码**:
```python
import akshare as ak

option_comm_info_df = ak.option_comm_info(symbol="工业硅期权")
print(option_comm_info_df)
```

**标签**: comm, option, 期权数据, info

---

#### ak.option_margin

- **描述**: 唯爱期货-期权保证金
- **数据源**: https://www.iweiai.com/qiquan/yuanyou
- **使用限制**: 单次返回指定 symbol 的所有数据

**输入参数**:
- `symbol` (str)*: symbol="原油"; 可以通过 ak.option_margin_symbol() 所有 symbol

**输出字段**:
- `合约标的` (object): -
- `合约代码` (object): -
- `结算价` (float64): -
- `交易乘数` (int64): -
- `买方权利金` (int64): -
- `卖方保证金` (float64): -
- `手续费单位` (object): -
- `开仓手续费` (int64): -
- `平今手续费` (int64): -
- `平昨手续费` (int64): -
- `手续费(开+平今)` (int64): -
- `更新时间` (object): -

**示例代码**:
```python
import akshare as ak

option_margin_df = ak.option_margin(symbol="原油期权")
print(option_margin_df)
```

**标签**: margin, option, 期权数据, 期货

---

#### ak.option_shfe_daily

- **描述**: 上海期货交易所-商品期权数据
- **数据源**: https://www.shfe.com.cn/reports/tradedata/dailyandweeklydata/
- **使用限制**: 单次返回指定 symbol 和 trade_date 的期权行情数据, 只能获取 20200824 之后的数据

**输入参数**:
- `symbol` (str)*: symbol="铜期权"; choice of {'原油期权', '铜期权', '铝期权', '锌期权', '铅期权', '螺纹钢期权', '镍期权', '锡期权', '氧化铝期权', '黄金期权', '白银期权', '丁二烯橡胶期权', '天胶期权'}
- `trade_date` (str)*: trade_date="20191017"

**输出字段**:
- `合约代码` (object): 
- `开盘价` (float64): 
- `最高价` (float64): 
- `最低价` (float64): 
- `收盘价` (float64): 
- `前结算价` (float64): 
- `结算价` (float64): 
- `涨跌1` (float64): 
- `涨跌2` (float64): 
- `成交量` (float64): 
- `持仓量` (float64): 
- `持仓量变化` (float64): 
- `成交额` (float64): 
- `德尔塔` (float64): Delta
- `行权量` (float64): 

**示例代码**:
```python
import akshare as ak

option_shfe_daily_one, option_shfe_daily_two = ak.option_shfe_daily(symbol="铝期权", trade_date="20200827")
print(option_shfe_daily_one)
print(option_shfe_daily_two)
```

**标签**: 期权数据, shfe, option, daily, 期货

---

#### ak.option_dce_daily

- **描述**: 大连商品交易所-商品期权数据
- **数据源**: http://www.dce.com.cn/dalianshangpin/xqsj/tjsj26/rtj/rxq/index.html
- **使用限制**: 单次返回指定 symbol 和 trade_date 的期权行情数据

**输入参数**:
- `symbol` (str)*: symbol="玉米期权"
- `trade_date` (str)*: trade_date="20191017"

**输出字段**:
- `商品名称` (object): 
- `合约名称` (object): 
- `开盘价` (float64): 
- `最高价` (float64): 
- `最低价` (float64): 
- `收盘价` (float64): 
- `前结算价` (float64): 
- `结算价` (float64): 
- `涨跌` (float64): 
- `涨跌1` (float64): 
- `成交量` (float64): 
- `持仓量` (float64): 
- `持仓量变化` (float64): 
- `成交额` (float64): 
- `行权量` (float64): 

**示例代码**:
```python
import akshare as ak

part_1, part_2 = ak.option_dce_daily(symbol="玉米期权", trade_date="20191017")
print(part_1)
print(part_2)
```

**标签**: daily, option, 期权数据, dce

---

#### ak.option_czce_daily

- **描述**: 郑州商品交易所-商品期权数据
- **数据源**: http://www.czce.com.cn/cn/jysj/mrhq/H770301index_1.htm
- **使用限制**: 单次返回指定 symbol 和 trade_date 的期权行情数据

**输入参数**:
- `symbol` (str)*: symbol="白糖期权"; 交易所上市的期权品种，最早上市的为 20170419 的白糖期权
- `trade_date` (str)*: trade_date="20191017"

**输出字段**:
- `品种代码` (object): 
- `昨结算` (float64): 
- `今开盘` (float64): 
- `最高价` (float64): 
- `最低价` (float64): 
- `今收盘` (float64): 
- `今结算` (float64): 
- `涨跌1` (float64): 
- `涨跌2` (float64): 
- `成交量(手)` (float64): 
- `空盘量` (float64): 
- `增减量` (float64): 
- `成交额(万元)` (float64): 
- `DELTA` (float64): 
- `隐含波动率` (float64): 
- `行权量` (float64): 

**示例代码**:
```python
import akshare as ak

option_czce_daily_df = ak.option_czce_daily(symbol="白糖期权", trade_date="20240711")
print(option_czce_daily_df)
```

**标签**: czce, option, 期权数据, daily

---

#### ak.option_gfex_daily

- **描述**: 广州期货交易所-商品期权数据
- **数据源**: http://www.gfex.com.cn/gfex/rihq/hqsj_tjsj.shtml
- **使用限制**: 单次返回指定 symbol 和 trade_date 的期权行情数据

**输入参数**:
- `symbol` (str)*: symbol="工业硅"; choice of {"工业硅", "碳酸锂"}
- `trade_date` (str)*: trade_date="20230724"; 交易日

**输出字段**:
- `商品名称` (object): 
- `合约名称` (object): 
- `开盘价` (float64): 
- `最高价` (float64): 
- `最低价` (float64): 
- `收盘价` (float64): 
- `前结算价` (float64): 
- `结算价` (float64): 
- `涨跌` (float64): 
- `涨跌1` (float64): 
- `Delta` (float64): 
- `成交量` (int64): 
- `持仓量` (int64): 
- `持仓量变化` (int64): 
- `成交额` (float64): 
- `行权量` (int64): 
- `隐含波动率` (float64): 

**示例代码**:
```python
import akshare as ak

option_gfex_daily_df = ak.option_gfex_daily(symbol="工业硅", trade_date="20230418")
print(option_gfex_daily_df)
```

**标签**: 期权数据, gfex, option, daily, 期货

---

#### ak.option_gfex_vol_daily

- **描述**: 广州期货交易所-商品期权数据-隐含波动参考值
- **数据源**: http://www.gfex.com.cn/gfex/rihq/hqsj_tjsj.shtml
- **使用限制**: 单次返回指定 symbol 和 trade_date 的期权行情数据

**输入参数**:
- `symbol` (str)*: symbol="工业硅"; choice of {"工业硅", "碳酸锂"}
- `trade_date` (str)*: trade_date="20230724"

**输出字段**:
- `合约系列` (object): 
- `隐含波动率` (float64): 

**示例代码**:
```python
import akshare as ak

option_gfex_vol_daily_df = ak.option_gfex_vol_daily(symbol="工业硅", trade_date="20230418")
print(option_gfex_vol_daily_df)
```

**标签**: vol, 期权数据, option, 期货, daily, gfex

---

#### ak.option_czce_hist

- **描述**: 郑州商品交易所的商品期权历史行情数据
- **数据源**: http://www.czce.com.cn/cn/jysj/lshqxz/H770319index_1.htm
- **使用限制**: 单次返回指定年份指定品种期权历史行情数据

**输入参数**:
- `year` (str)*: year="2019"; 指定年份
- `symbol` (str)*: symbol="SR"; choice of {"白糖": "SR", "棉花": "CF", "PTA": "TA", "甲醇": "MA", "菜籽粕": "RM", "动力煤": "ZC", "菜籽油": "OI", "花生": "PK", "对二甲苯": "PX", "烧碱": "SH", "纯碱": "SA", "短纤": "PF", "锰硅": "SM", "硅铁": "SF", "尿素": "UR", "苹果": "AP", "红枣": "CJ", "玻璃": "FG", "瓶片": "PR"}

**输出字段**:
- `交易日期` (object): 
- `品种代码` (object): 
- `昨结算` (float64): 
- `今开盘` (float64): 
- `最高价` (float64): 
- `最低价` (float64): 
- `今收盘` (float64): 
- `今结算` (float64): 
- `涨跌1` (float64): 
- `涨跌2` (float64): 
- `成交量(手)` (object): 
- `空盘量` (object): 
- `增减量` (object): 
- `成交额(万元)` (object): 
- `DELTA` (float64): 
- `隐含波动率` (float64): 
- `行权量` (float64): 

**示例代码**:
```python
import akshare as ak

option_czce_hist_df = ak.option_czce_hist(symbol="RM", year="2025")
print(option_czce_hist_df)
```

**标签**: 期权数据, option, czce, 历史, hist, 行情

---

### 期货数据 (52 个API)

#### ak.futures_fees_info

- **描述**: openctp 期货交易费用参照表
- **数据源**: http://openctp.cn/fees.html
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `交易所` (object): -
- `合约代码` (object): -
- `合约名称` (object): -
- `品种代码` (object): -
- `品种名称` (object): -
- `合约乘数` (int64): -
- `最小跳动` (float64): -
- `开仓费率（按金额）` (float64): -
- `开仓费用（按手）` (float64): -
- `平仓费率（按金额）` (float64): -
- `平仓费用（按手）` (float64): -
- `平今费率（按金额）` (float64): -
- `平今费用（按手）` (float64): -
- `做多保证金率（按金额）` (float64): -
- `做多保证金（按手）` (int64): -
- `做空保证金率（按金额）` (float64): -
- `做空保证金（按手）` (int64): -
- `上日结算价` (float64): -
- `上日收盘价` (float64): -
- `最新价` (float64): -
- `成交量` (int64): -
- `持仓量` (int64): -
- `1手开仓费用` (float64): -
- `1手平仓费用` (float64): -
- `1手平今费用` (float64): -
- `做多1手保证金` (float64): -
- `做空1手保证金` (float64): -
- `1Tick平仓盈亏` (float64): -
- `2Tick平仓盈亏` (float64): -
- `1Tick平仓收益率` (object): -
- `2Tick平仓收益率` (object): -
- `1Tick平今盈亏` (float64): -
- `2Tick平今盈亏` (float64): -
- `1Tick平今收益率` (object): -
- `2Tick平今收益率` (object): -
- `更新时间` (object): -

**示例代码**:
```python
import akshare as ak

futures_fees_info_df = ak.futures_fees_info()
print(futures_fees_info_df)
```

**标签**: futures, 期货数据, info, fees, 期货

---

#### ak.futures_comm_info

- **描述**: 九期网-期货手续费数据
- **数据源**: https://www.9qihuo.com/qihuoshouxufei
- **使用限制**: 单次返回指定 symbol 的所有数据

**输入参数**:
- `symbol` (str)*: symbol="所有"; choice of {"所有", "上海期货交易所", "大连商品交易所", "郑州商品交易所", "上海国际能源交易中心", "中国金融期货交易所", "广州期货交易所"}

**输出字段**:
- `交易所名称` (object): -
- `合约名称` (object): -
- `合约代码` (object): -
- `现价` (float64): -
- `涨停板` (float64): -
- `跌停板` (float64): -
- `保证金-买开` (float64): 注意单位: %
- `保证金-卖开` (float64): 注意单位: %
- `保证金-每手` (float64): 注意单位: 元
- `手续费标准-开仓-万分之` (float64): -
- `手续费标准-开仓-元` (object): -
- `手续费标准-平昨-万分之` (float64): -
- `手续费标准-平昨-元` (object): -
- `手续费标准-平今-万分之` (float64): -
- `手续费标准-平今-元` (object): -
- `每跳毛利` (int64): 注意单位: 元
- `手续费` (float64): 注意: 开+平
- `每跳净利` (float64): 注意单位: 元
- `备注` (object): 是否主力合约
- `手续费更新时间` (object): -
- `价格更新时间` (object): -

**示例代码**:
```python
import akshare as ak

futures_comm_info_df = ak.futures_comm_info(symbol="所有")
print(futures_comm_info_df)
```

**标签**: 期货数据, info, futures, comm, 期货

---

#### ak.futures_rule

- **描述**: 国泰君安期货-交易日历数据表
- **数据源**: https://www.gtjaqh.com/pc/calendar.html
- **使用限制**: 单次返回指定交易日所有合约的交易日历数据

**输入参数**:
- `date` (str)*: date="20231205"; 需要指定为交易日, 且是近期的日期

**输出字段**:
- `交易所` (object): -
- `品种` (object): -
- `代码` (object): -
- `交易保证金比例` (float64): 注意单位: %
- `涨跌停板幅度` (float64): 注意单位: %
- `合约乘数` (int64): -
- `最小变动价位` (float64): -
- `限价单每笔最大下单手数` (int64): -
- `特殊合约参数调整` (object): -
- `调整备注` (object): -

**示例代码**:
```python
import akshare as ak

futures_rule_df = ak.futures_rule(date="20231205")
print(futures_rule_df)
```

**标签**: rule, 期货, 期货数据, futures

---

#### ak.futures_inventory_99

- **描述**: 99 期货网-大宗商品库存数据
- **数据源**: https://www.99qh.com/data/stockIn?productId=61
- **使用限制**: 单次返回指定 symbol 的具体品种的期货库存数据, 仓单日报数据

**输入参数**:
- `symbol` (str)*: symbol='豆一'; 交易所对应的具体品种中文名称或者英文代码; 如：大连商品交易所的豆一; 具体品种查询：https://www.99qh.com/data/stockIn?productId=61

**输出字段**:
- `日期` (object): -
- `收盘价` (float64): -
- `库存` (int64): -

**示例代码**:
```python
import akshare as ak

futures_inventory_99_df = ak.futures_inventory_99(symbol='豆一')
print(futures_inventory_99_df)
```

**标签**: 99, 期货数据, inventory, futures, 期货

---

#### ak.futures_inventory_em

- **描述**: 东方财富网-期货数据-库存数据; 近 60 个交易日的期货库存日频率数据
- **数据源**: http://data.eastmoney.com/ifdata/kcsj.html
- **使用限制**: 返回指定交易所指定品种的期货库存数据, 仓单日报数据

**输入参数**:
- `symbol` (str)*: symbol="A"; 支持品种代码和中文名称，中文名称参见：https://data.eastmoney.com/ifdata/kcsj.html

**输出字段**:
- `日期` (object): 日期
- `库存` (int64): 库存数据
- `增减` (float64): 相对前一个交易日的增减

**示例代码**:
```python
import akshare as ak

futures_inventory_em_df = ak.futures_inventory_em(symbol="A")
print(futures_inventory_em_df)
```

**标签**: 期货数据, 期货, inventory, futures, em

---

#### ak.futures_dce_position_rank

- **描述**: 大连商品交易所指定交易日的具体合约的持仓排名
- **数据源**: http://www.dce.com.cn/dalianshangpin/xqsj/tjsj26/rtj/rcjccpm/index.html
- **使用限制**: 单次返回所有合约的持仓排名数据, 返回以合约名字为键, 具体排名数据为值的字典

**输入参数**:
- `date` (str)*: date="20200511"; 指定交易日, 该数据接口可以获取从 2000 年开始的数据, 20160104 由于交易所数据问题，返回为空可以调用 **futures_dce_position_rank_other** 来返回数据
- `vars_list` (list)*: vars_list=cons.contract_symbols; 指定品种，比如：["C", "CS"]

**输出字段**:
- `long_open_interest` (object): 持买单量
- `long_open_interest_chg` (float64): 持买单量-增减
- `long_party_name` (object): 会员简称
- `rank` (float64): 名次
- `short_open_interest` (float64): 持卖单量
- `short_open_interest_chg` (float64): 持买单量-增减
- `short_party_name` (object): 会员简称
- `vol` (float64): 成交量
- `vol_chg` (float64): 成交量-增减
- `vol_party_name` (object): 会员简称
- `symbol` (object): 具体合约
- `variety` (object): 品种

**示例代码**:
```python
import akshare as ak

futures_dce_detail_dict = ak.futures_dce_position_rank(date="20200513")
print(futures_dce_detail_dict)
```

**标签**: position, rank, futures, 期货数据, dce

---

#### ak.futures_gfex_position_rank

- **描述**: 广州期货交易所-日成交持仓排名
- **数据源**: http://www.gfex.com.cn/gfex/rcjccpm/hqsj_tjsj.shtml
- **使用限制**: 单次返回所有合约的日成交持仓排名数据, 返回以合约名字为键, 具体排名数据为值的字典

**输入参数**:
- `date` (str)*: date="20231113"; 指定交易日, 该数据接口可以获取从 20231110 开始的日成交持仓排名数据
- `vars_list` (list)*: vars_list=None; 指定品种，比如：['SI', 'LC']

**输出字段**:
- `rank` (int64): 名次
- `vol_party_name` (object): 会员简称
- `vol` (int64): 成交量
- `vol_chg` (int64): 成交量-增减
- `long_party_name` (object): 会员简称
- `long_open_interest` (int64): 持买单量
- `long_open_interest_chg` (int64): 持买单量-增减
- `short_party_name` (object): 会员简称
- `short_open_interest` (int64): 持卖单量
- `short_open_interest_chg` (int64): 持卖单量-增减
- `symbol` (object): 具体合约
- `variety` (object): 品种

**示例代码**:
```python
import akshare as ak

futures_gfex_position_rank_dict = ak.futures_gfex_position_rank(date="20231113")
print(futures_gfex_position_rank_dict)
```

**标签**: position, 期货数据, rank, 期货, futures, gfex

---

#### ak.futures_czce_warehouse_receipt

- **描述**: 郑州商品交易所-交易数据-仓单日报
- **数据源**: http://www.czce.com.cn/cn/jysj/cdrb/H770310index_1.htm
- **使用限制**: 单次返回当前交易日的所有仓单日报数据

**输入参数**:
- `date` (str)*: date="20200702"; 交易日

**输出字段**:
- `键值对字典` (dict): 键值对, 键为品种代码, 值为 pandas.DataFrame 格式的数据

**示例代码**:
```python
import akshare as ak

futures_czce_warehouse_receipt_df = ak.futures_czce_warehouse_receipt(date="20200702")
print(futures_czce_warehouse_receipt_df)
```

**标签**: warehouse, czce, receipt, futures, 期货数据

---

#### ak.futures_dce_warehouse_receipt

- **描述**: 大连商品交易所-行情数据-统计数据-日统计-仓单日报
- **数据源**: http://www.dce.com.cn/dalianshangpin/xqsj/tjsj26/rtj/cdrb/index.html
- **使用限制**: 单次返回当前交易日的所有仓单日报数据

**输入参数**:
- `date` (str)*: date="20200702"; 交易日

**输出字段**:
- `键值对字典` (dict): 键值对, 键为品种代码, 值为 pandas.DataFrame 格式的数据

**示例代码**:
```python
import akshare as ak

futures_dce_warehouse_receipt_df = ak.futures_dce_warehouse_receipt(date="20200702")
print(futures_dce_warehouse_receipt_df)
```

**标签**: 行情, warehouse, receipt, futures, 期货数据, dce

---

#### ak.futures_shfe_warehouse_receipt

- **描述**: 提供上海期货交易所指定交割仓库期货仓单日报
- **数据源**: https://tsite.shfe.com.cn/statements/dataview.html?paramid=dailystock&paramdate=20200703
- **使用限制**: 单次返回当前交易日的所有仓单日报数据

**输入参数**:
- `date` (str)*: date="20200702"; 交易日

**输出字段**:
- `键值对字典` (dict): 键值对, 键为品种代码, 值为 pandas.DataFrame 格式的数据

**示例代码**:
```python
import akshare as ak

futures_shfe_warehouse_receipt_df = ak.futures_shfe_warehouse_receipt(date="20200702")
print(futures_shfe_warehouse_receipt_df)
```

**标签**: warehouse, shfe, 期货, receipt, futures, 期货数据

---

#### ak.futures_gfex_warehouse_receipt

- **描述**: 广州期货交易所-行情数据-仓单日报
- **数据源**: http://www.gfex.com.cn/gfex/cdrb/hqsj_tjsj.shtml
- **使用限制**: 单次返回当前交易日的所有仓单日报数据

**输入参数**:
- `date` (str)*: date="20240122"; 交易日

**输出字段**:
- `键值对字典` (dict): 键值对, 键为品种代码, 值为 pandas.DataFrame 格式的数据

**示例代码**:
```python
import akshare as ak

futures_gfex_warehouse_receipt_df = ak.futures_gfex_warehouse_receipt(date="20240122")
print(futures_gfex_warehouse_receipt_df)
```

**标签**: 行情, 期货数据, warehouse, 期货, receipt, futures, gfex

---

#### ak.futures_to_spot_dce

- **描述**: 大连商品交易所-期转现统计数据
- **数据源**: http://www.dce.com.cn/dalianshangpin/xqsj/tjsj26/jgtj/qzxcx/index.html
- **使用限制**: 单次返回指定交易日的期转现统计数据

**输入参数**:
- `date` (str)*: date="202312"; 交易年月

**输出字段**:
- `合约代码` (object): -
- `期转现发生日期` (object): -
- `期转现数量` (int64): 注意单位: 手

**示例代码**:
```python
import akshare as ak

futures_to_spot_dce_df = ak.futures_to_spot_dce(date="202312")
print(futures_to_spot_dce_df)
```

**标签**: futures, spot, to, 期货数据, dce

---

#### ak.futures_to_spot_czce

- **描述**: 郑州商品交易所-期转现统计数据
- **数据源**: http://www.czce.com.cn/cn/jysj/qzxtj/H770311index_1.htm
- **使用限制**: 单次返回指定交易日的期转现统计数据

**输入参数**:
- `date` (str)*: date="20210112"; 交易日

**输出字段**:
- `合约代码` (object): -
- `合约数量` (int64): 注意: 单边计算

**示例代码**:
```python
import akshare as ak

futures_to_spot_czce_df = ak.futures_to_spot_czce(date="20231228")
print(futures_to_spot_czce_df)
```

**标签**: futures, czce, spot, to, 期货数据

---

#### ak.futures_to_spot_shfe

- **描述**: 上海期货交易所-期转现数据
- **数据源**: https://tsite.shfe.com.cn/statements/dataview.html?paramid=kx
- **使用限制**: 单次返回指定交易月份的期转现数据

**输入参数**:
- `date` (str)*: date="202312"; 交易月份

**输出字段**:
- `日期` (object): -
- `合约` (object): -
- `交割量` (float64): -
- `期转现量` (float64): -

**示例代码**:
```python
import akshare as ak

futures_to_spot_shfe_df = ak.futures_to_spot_shfe(date="202312")
print(futures_to_spot_shfe_df)
```

**标签**: futures, shfe, 期货, spot, to, 期货数据

---

#### ak.futures_delivery_dce

- **描述**: 大连商品交易所-交割统计
- **数据源**: http://www.dce.com.cn/dalianshangpin/xqsj/tjsj26/jgtj/jgsj/index.html
- **使用限制**: 单次返回指定交易月份的交割统计数据

**输入参数**:
- `date` (str)*: date="202312"; 交易月份

**输出字段**:
- `品种` (object): -
- `合约` (object): -
- `交割日期` (object): -
- `交割量` (int64): -
- `交割金额` (int64): -

**示例代码**:
```python
import akshare as ak

futures_delivery_dce_df = ak.futures_delivery_dce(date="202312")
print(futures_delivery_dce_df)
```

**标签**: delivery, 期货数据, dce, futures

---

#### ak.futures_delivery_czce

- **描述**: 郑州商品交易所-交割统计
- **数据源**: http://www.czce.com.cn/cn/jysj/ydjgcx/H770316index_1.htm
- **使用限制**: 单次返回指定交易月份的交割统计数据

**输入参数**:
- `date` (str)*: date="20210112"; 交易日

**输出字段**:
- `品种` (object): -
- `交割数量` (int64): 按单边统计
- `交割额` (int64): 注意单位: 元; 按单边统计

**示例代码**:
```python
import akshare as ak

futures_delivery_monthly_czce_df = ak.futures_delivery_czce(date="20210112")
print(futures_delivery_monthly_czce_df)
```

**标签**: czce, delivery, 期货数据, futures

---

#### ak.futures_delivery_shfe

- **描述**: 上海期货交易所-交割统计
- **数据源**: https://tsite.shfe.com.cn/statements/dataview.html?paramid=kx
- **使用限制**: 单次返回指定交易月份的交割统计数据

**输入参数**:
- `date` (str)*: date="202312"; 交易月份

**输出字段**:
- `品种` (object): -
- `交割量-本月` (int64): 注意单位: 手; 交割量单边计算; 交割数据统计期为上月 16 日到本月 15 日
- `交割量-比重` (float64): 注意单位: %
- `交割量-本年累计` (int64): 注意单位: 手; 交割量单边计算; 交割数据统计期为上月 16 日到本月 15 日
- `交割量-累计同比` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

futures_delivery_shfe_df = ak.futures_delivery_shfe(date="202312")
print(futures_delivery_shfe_df)
```

**标签**: delivery, 期货数据, shfe, futures, 期货

---

#### ak.futures_delivery_match_dce

- **描述**: 大连商品交易所-交割配对
- **数据源**: http://www.dce.com.cn/dalianshangpin/xqsj/tjsj26/jgtj/jgsj/index.html
- **使用限制**: 单次返回指定品种的的交割配对数据

**输入参数**:
- `symbol` (str)*: symbol="a"; 交易品种

**输出字段**:
- `合约号` (object): -
- `配对日期` (object): -
- `买会员号` (object): -
- `配对手数` (int64): -
- `卖会员号` (object): -
- `交割结算价` (float64): -

**示例代码**:
```python
import akshare as ak

futures_delivery_match_dce_df = ak.futures_delivery_match_dce(symbol="a")
print(futures_delivery_match_dce_df)
```

**标签**: delivery, match, futures, 期货数据, dce

---

#### ak.futures_delivery_match_czce

- **描述**: 郑州商品交易所-交割配对
- **数据源**: http://www.czce.com.cn/cn/jysj/jgpd/H770308index_1.htm
- **使用限制**: 单次返回指定品种的的交割配对数据

**输入参数**:
- `date` (str)*: date="20210106"; 交易日

**输出字段**:
- `卖方会员` (object): -
- `卖方会员-会员简称` (object): -
- `买方会员` (object): -
- `买方会员-会员简称` (object): -
- `交割量` (float64): 注意单位: 手(单边计算)
- `配对日期` (object): -
- `合约代码` (object): -

**示例代码**:
```python
import akshare as ak

futures_delivery_match_czce_df = ak.futures_delivery_match_czce(date="20210106")
print(futures_delivery_match_czce_df)
```

**标签**: delivery, match, czce, futures, 期货数据

---

#### ak.futures_stock_shfe_js

- **描述**: 金十财经-上海期货交易所指定交割仓库库存周报
- **数据源**: https://datacenter.jin10.com/reportType/dc_shfe_weekly_stock
- **使用限制**: 单次返回指定 date 的库存周报数据

**输入参数**:
- `date` (str)*: date="20240419"; 库存周报只在每周的最后一个交易日公布数据

**输出字段**:
- `商品` (object): -
- `期货总量{随日期变动}` (int64): -
- `期货总量{随日期变动}}` (int64): -
- `增减` (int64): -
- `增减幅度` (float64): -

**示例代码**:
```python
import akshare as ak

futures_stock_shfe_js_df = ak.futures_stock_shfe_js(date="20240419")
print(futures_stock_shfe_js_df)
```

**标签**: stock, shfe, js, 期货, futures, 期货数据

---

#### ak.futures_hold_pos_sina

- **描述**: 新浪财经-期货-成交持仓
- **数据源**: https://vip.stock.finance.sina.com.cn/q/view/vFutures_Positions_cjcc.php
- **使用限制**: 单次返回指定合约的成交持仓数据

**输入参数**:
- `symbol` (str)*: symbol="成交量"; choice of {"成交量", "多单持仓", "空单持仓"}
- `contract` (str)*: contract="OI2501"; 只限于商品期货
- `date` (str)*: date="20240223"

**输出字段**:
- `名次` (int64): -
- `会员简称` (object): -
- `成交量` (int64): -
- `比上交易增减` (int64): -

**示例代码**:
```python
import akshare as ak

futures_hold_pos_sina_df = ak.futures_hold_pos_sina(symbol="成交量", contract="OI2501", date="20241016")
print(futures_hold_pos_sina_df)
```

**标签**: hold, 期货, futures, sina, 期货数据, pos

---

#### ak.futures_spot_sys

- **描述**: 生意社-商品与期货-现期图
- **数据源**: https://www.100ppi.com/sf/792.html
- **使用限制**: 单次返回指定品种的现期图数据

**输入参数**:
- `symbol` (str)*: symbol="铜"; 期货品种
- `contract` (str)*: indicator="市场价格"; choice of {"市场价格", "基差率", "主力基差"}

**输出字段**:
- `日期` (object): -
- `现货价格` (float64): -
- `主力合约` (float64): -
- `最近合约` (float64): -

**示例代码**:
```python
import akshare as ak

futures_spot_sys_df = ak.futures_spot_sys(symbol="铜", indicator="市场价格")
print(futures_spot_sys_df)
```

**标签**: futures, 期货数据, sys, spot, 期货

---

#### ak.futures_contract_info_shfe

- **描述**: 上海期货交易所-交易所服务-业务数据-交易参数汇总查询
- **数据源**: https://tsite.shfe.com.cn/bourseService/businessdata/summaryinquiry/
- **使用限制**: 单次返回指定 date 的期货合约信息数据

**输入参数**:
- `date` (str)*: date="20240513"; 交易日

**输出字段**:
- `合约代码` (object): -
- `上市日` (object): -
- `到期日` (object): -
- `开始交割日` (object): -
- `最后交割日` (object): -
- `挂牌基准价` (float64): -
- `交易日` (object): -
- `更新时间` (object): -

**示例代码**:
```python
import akshare as ak

futures_contract_info_shfe_df = ak.futures_contract_info_shfe(date="20240513")
print(futures_contract_info_shfe_df)
```

**标签**: shfe, 期货, info, contract, futures, 期货数据

---

#### ak.futures_contract_info_ine

- **描述**: 上海国际能源交易中心-业务指南-交易参数汇总(期货)
- **数据源**: https://www.ine.cn/bourseService/summary/?name=currinstrumentprop
- **使用限制**: 单次返回指定 date 的期货合约信息数据

**输入参数**:
- `date` (str)*: date="20241129"; 交易日

**输出字段**:
- `合约代码` (object): -
- `上市日` (object): -
- `到期日` (object): -
- `开始交割日` (object): -
- `最后交割日` (object): -
- `挂牌基准价` (float64): -
- `交易日` (object): -

**示例代码**:
```python
import akshare as ak

futures_contract_info_ine_df = ak.futures_contract_info_ine(date="20241129")
print(futures_contract_info_ine_df)
```

**标签**: 期货, info, contract, futures, ine, 期货数据

---

#### ak.futures_contract_info_dce

- **描述**: 大连商品交易所-业务/服务-业务参数-交易参数-合约信息查询
- **数据源**: http://www.dce.com.cn/dalianshangpin/ywfw/ywcs/jycs/hyxxcx/index.html
- **使用限制**: 单次返回最近交易日的期货合约信息数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `品种` (object): -
- `合约代码` (object): -
- `交易单位` (int64): -
- `最小变动价位` (float64): -
- `开始交易日` (object): -
- `最后交易日` (object): -
- `最后交割日` (object): -

**示例代码**:
```python
import akshare as ak

futures_contract_info_dce_df = ak.futures_contract_info_dce()
print(futures_contract_info_dce_df)
```

**标签**: info, contract, futures, 期货数据, dce

---

#### ak.futures_contract_info_czce

- **描述**: 郑州商品交易所-交易数据-参考数据
- **数据源**: http://www.czce.com.cn/cn/jysj/cksj/H770322index_1.htm
- **使用限制**: 单次返回指定 date 的期货合约信息数据

**输入参数**:
- `date` (str)*: date="20240228"; 交易日

**输出字段**:
- `产品名称` (object): -
- `合约代码` (object): -
- `产品代码` (object): -
- `产品类型` (object): -
- `交易所MIC编码` (object): -
- `交易场所` (object): -
- `交易时间节假日除外` (object): -
- `交易国家ISO编码` (object): -
- `交易币种ISO编码` (object): -
- `结算币种ISO编码` (object): -
- `到期时间待国家公布2025年节假日安排后进行调整` (object): -
- `结算方式` (object): -
- `挂牌频率` (object): -
- `最小变动价位` (object): -
- `最小变动价值` (object): -
- `交易单位` (object): -
- `计量单位` (object): -
- `最大下单量` (object): -
- `日持仓限额期货公司会员不限仓` (object): -
- `大宗交易最小规模` (object): -
- `是否受CESR监管` (object): -
- `是否为灵活合约` (object): -
- `上市周期该产品的所有合约月份` (object): -
- `交割通知日` (object): -
- `第一交易日` (object): -
- `最后交易日待国家公布2025年节假日安排后进行调整` (object): -
- `交割结算日` (object): -
- `月份代码` (object): -
- `年份代码` (object): -
- `最后交割日` (object): -
- `车（船）板最后交割日` (object): -
- `合约交割月份本合约交割月份` (object): -
- `交易保证金率` (object): -
- `涨跌停板` (object): -
- `费用币种ISO编码` (object): -
- `交易手续费` (float64): -
- `手续费收取方式` (object): -
- `交割手续费` (float64): -
- `平今仓手续费` (float64): -
- `交易限额` (float64): -

**示例代码**:
```python
import akshare as ak

futures_contract_info_czce_df = ak.futures_contract_info_czce(date="20240228")
print(futures_contract_info_czce_df)
```

**标签**: czce, info, contract, futures, 期货数据

---

#### ak.futures_contract_info_gfex

- **描述**: 广州期货交易所-业务/服务-合约信息
- **数据源**: http://www.gfex.com.cn/gfex/hyxx/ywcs.shtml
- **使用限制**: 单次返回最近交易日的期货合约信息数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `品种` (object): -
- `合约代码` (object): -
- `交易单位` (int64): -
- `最小变动单位` (int64): -
- `开始交易日` (object): -
- `最后交易日` (object): -
- `最后交割日` (object): -

**示例代码**:
```python
import akshare as ak

futures_contract_info_gfex_df = ak.futures_contract_info_gfex()
print(futures_contract_info_gfex_df)
```

**标签**: 期货数据, 期货, info, contract, futures, gfex

---

#### ak.futures_contract_info_cffex

- **描述**: 中国金融期货交易所-数据-交易参数
- **数据源**: http://www.gfex.com.cn/gfex/hyxx/ywcs.shtml
- **使用限制**: 单次返回指定 date 的期货合约信息数据

**输入参数**:
- `date` (str)*: date="20240228"; 交易日

**输出字段**:
- `合约代码` (object): -
- `合约月份` (object): -
- `挂盘基准价` (float64): -
- `上市日` (object): -
- `最后交易日` (object): -
- `涨停板幅度` (object): -
- `跌停板幅度` (object): -
- `涨停板价位` (float64): -
- `跌停板价位` (float64): -
- `持仓限额` (int64): -
- `品种` (object): -
- `查询交易日` (object): -

**示例代码**:
```python
import akshare as ak

futures_contract_info_cffex_df = ak.futures_contract_info_cffex(date="20240228")
print(futures_contract_info_cffex_df)
```

**标签**: 期货, info, contract, futures, cffex, 期货数据

---

#### ak.futures_zh_spot

- **描述**: 新浪财经-期货页面的实时行情数据
- **数据源**: https://finance.sina.com.cn/futuremarket/
- **使用限制**: 单次返回当日可以订阅的所有期货品种数据

**输入参数**:
- `subscribe_list` (str)*: 需要订阅的合约代码; e.g., 按照示例获取
- `market` (str)*: market="CF"; market="CF": 商品期货, market="FF": 金融期货
- `adjust` (str)*: adjust='0'; adjust='1': 返回合约、交易所和最小变动单位的实时数据, 返回数据会变慢

**输出字段**:
- `symbol` (object): 品种
- `time` (object): 时间, e.g., 144050表示下午14点40分50秒
- `open` (float64): 开盘
- `high` (float64): 高
- `low` (float64): 低
- `current_price` (float64): 当前价格(买价)
- `bid_price` (float64): 买
- `ask_price` (float64): 卖价
- `buy_vol` (int64): 买量
- `sell_vol` (int64): 卖量
- `hold` (float64): 持仓量
- `volume` (int64): 成交量
- `avg_price` (float64): 均价
- `last_close` (float64): 上一个交易日的收盘价
- `last_settle_price` (float64): 上一个交易日的结算价

**示例代码**:
```python
import akshare as ak

futures_zh_spot_df = ak.futures_zh_spot(symbol='V2205', market="CF", adjust='0')
print(futures_zh_spot_df)
```

**标签**: futures, zh, 行情, 期货数据, spot, 期货, 实时

---

#### ak.futures_zh_realtime

- **描述**: 新浪财经-期货实时行情数据
- **数据源**: https://vip.stock.finance.sina.com.cn/quotes_service/view/qihuohangqing.html#titlePos_1
- **使用限制**: 单次返回指定 symbol 的数据

**输入参数**:
- `symbol` (str)*: symbol="白糖", 品种名称；可以通过 ak.futures_symbol_mark() 获取所有品种命名表

**输出字段**:
- `symbol` (object): 合约代码
- `exchange` (object): 交易所
- `name` (object): 合约中文名称
- `trade` (float64): 最新价
- `settlement` (float64): 动态结算
- `presettlement` (float64): 昨日结算
- `open` (float64): 今开
- `high` (float64): 最高
- `low` (float64): 最低
- `close` (float64): 收盘
- `bidprice1` (float64): 买入
- `askprice1` (float64): 卖出
- `bidvol1` (int64): 买量
- `askvol1` (int64): 卖量
- `volume` (int64): 成交量
- `position` (int64): 持仓量
- `ticktime` (object): 时间
- `tradedate` (object): 日期
- `preclose` (float64): 前收盘价
- `changepercent` (float64): 涨跌幅
- `bid` (float64): -
- `ask` (float64): -
- `prevsettlement` (float64): 前结算价

**示例代码**:
```python
import akshare as ak

futures_zh_realtime_df = ak.futures_zh_realtime(symbol="白糖")
print(futures_zh_realtime_df)
```

**标签**: zh, 行情, 期货数据, futures, 期货, 实时, realtime

---

#### ak.futures_zh_minute_sina

- **描述**: 新浪财经-期货-分时数据
- **数据源**: http://vip.stock.finance.sina.com.cn/quotes_service/view/qihuohangqing.html#titlePos_3
- **使用限制**: 单次返回指定 symbol 和 period 的分时数据

**输入参数**:
- `symbol` (str)*: symbol="IF2008"; 具体合约(期货品种符号需要大写), 可以通过调用 ak.match_main_contract(symbol="cffex") 接口获取, 或者访问网页获取
- `period` (str)*: period="1"; choice of {"1": "1分钟", "5": "5分钟", "15": "15分钟", "30": "30分钟", "60": "60分钟"}

**输出字段**:
- `datetime` (object): -
- `open` (float64): -
- `high` (float64): -
- `low` (float64): -
- `close` (float64): -
- `volume` (int64): -
- `hold` (int64): 持仓量

**示例代码**:
```python
import akshare as ak

futures_zh_minute_sina_df = ak.futures_zh_minute_sina(symbol="RB0", period="1")
print(futures_zh_minute_sina_df)
```

**标签**: zh, minute, 期货, futures, sina, 期货数据

---

#### ak.futures_hist_em

- **描述**: 东方财富网-期货行情-行情数据
- **数据源**: https://qhweb.eastmoney.com/quote
- **使用限制**: 单次返回指定 symbol 的所有数据; 只能获取当期合约;

**输入参数**:
- `symbol` (str)*: symbol="热卷主连"; 具体合约可以通过 ak.futures_hist_table_em() 获取所有当期能获取数据的合约表
- `period` (str)*: period="daily"; choice of {"daily", "weekly", "monthly"}
- `start_date` (str)*: start_date="19900101";
- `end_date` (str)*: end_date="20500101";

**输出字段**:
- `时间` (object): -
- `开盘` (int64): -
- `最高` (int64): -
- `最低` (int64): -
- `收盘` (int64): -
- `涨跌` (int64): -
- `涨跌幅` (float64): 注意单位: %
- `成交量` (int64): -
- `成交额` (int64): -
- `持仓量` (int64): -

**示例代码**:
```python
import akshare as ak

futures_hist_em_df = ak.futures_hist_em(symbol="热卷主连", period="daily")
print(futures_hist_em_df)
```

**标签**: futures, em, 行情, 期货数据, hist, 期货

---

#### ak.futures_zh_daily_sina

- **描述**: 新浪财经-期货-日频数据
- **数据源**: https://finance.sina.com.cn/futures/quotes/V2105.shtml
- **使用限制**: 单次返回指定 symbol 的所有日频数据; 期货连续合约为 品种代码+0，比如螺纹钢连续合约为 RB0;

**输入参数**:
- `symbol` (str)*: symbol="RB0"; 具体合约可以通过 ak.match_main_contract(symbol="shfe") 获取或者访问网页

**输出字段**:
- `date` (object): -
- `open` (float64): 开盘价
- `high` (float64): 最高价
- `low` (float64): 最低价
- `close` (float64): 收盘价
- `volume` (int64): 成交量
- `hold` (int64): 持仓量
- `settle` (float64): 结算价

**示例代码**:
```python
import akshare as ak

futures_zh_daily_sina_df = ak.futures_zh_daily_sina(symbol="RB0")
print(futures_zh_daily_sina_df)
```

**标签**: zh, 期货, daily, futures, sina, 期货数据

---

#### ak.get_futures_daily

- **描述**: 提供各交易所各品种的网站的历史行情数据, 其中 20040625, 20070604, 20081226, 20090119 原网页数据缺失
- **数据源**: 各交易所网站
- **使用限制**: 单次返回指定时间段指定交易所的所有期货品种历史数据

**输入参数**:
- `start_date` (str)*: start_date="20200701"
- `end_date` (str)*: end_date="20200716"
- `market` (str)*: market="DCE"; choice of {"CFFEX", "INE", "CZCE", "DCE", "SHFE", "GFEX"}

**输出字段**:
- `symbol` (str): 合约
- `date` (str): 交易日
- `open` (float): 开盘价
- `high` (float): 最高价
- `low` (float): 最低价
- `close` (str): 收盘价
- `volume` (str): 成交量
- `open_interest` (str): 持仓量
- `turnover` (float): 成交额
- `settle` (float): 结算价
- `pre_settle` (float): 前结算价
- `variety` (str): 品种

**示例代码**:
```python
import akshare as ak

get_futures_daily_df = ak.get_futures_daily(start_date="20200701", end_date="20200716", market="DCE")
print(get_futures_daily_df)
```

**标签**: get, 行情, 历史, daily, futures, 期货数据

---

#### ak.futures_hq_subscribe_exchange_symbol

- **描述**: 新浪财经-外盘商品期货品种代码表数据
- **数据源**: https://finance.sina.com.cn/money/future/hf.html
- **使用限制**: 单次返回当前交易日的订阅的所有期货品种的品种代码表数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `symbol` (object): -
- `code` (object): -

**示例代码**:
```python
import akshare as ak

futures_hq_subscribe_exchange_symbol_df = ak.futures_hq_subscribe_exchange_symbol()
print(futures_hq_subscribe_exchange_symbol_df)
```

**标签**: symbol, exchange, 期货, futures, subscribe, hq, 期货数据

---

#### ak.futures_foreign_commodity_realtime

- **描述**: 新浪财经-外盘商品期货数据
- **数据源**: https://finance.sina.com.cn/money/future/hf.html
- **使用限制**: 单次返回当前交易日的订阅的所有期货品种的数据

**输入参数**:
- `symbol` (list or str)*: 需要订阅的合约代码; 调用 **ak.futures_hq_subscribe_exchange_symbol()** 获取字段及代码对应表

**输出字段**:
- `名称` (object): -
- `最新价` (float64): -
- `人民币报价` (float64): -
- `涨跌额` (float64): -
- `涨跌幅` (float64): -
- `开盘价` (float64): -
- `最高价` (float64): -
- `最低价` (float64): -
- `昨日结算价` (float64): -
- `持仓量` (float64): -
- `买价` (float64): -
- `卖价` (float64): -
- `行情时间` (object): -
- `日期` (object): -

**示例代码**:
```python
import akshare as ak

futures_foreign_commodity_realtime_df = ak.futures_foreign_commodity_realtime(symbol='CT,NID')
print(futures_foreign_commodity_realtime_df)
```

**标签**: commodity, 期货, futures, foreign, 期货数据, realtime

---

#### ak.futures_global_spot_em

- **描述**: 东方财富网-行情中心-期货市场-国际期货-实时行情数据
- **数据源**: https://quote.eastmoney.com/center/gridlist.html#futures_global
- **使用限制**: 单次返回所有期货品种的实时行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌额` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `今开` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `昨结` (float64): -
- `成交量` (int64): -
- `买盘` (int64): -
- `卖盘` (int64): -
- `持仓量` (int64): -

**示例代码**:
```python
import akshare as ak

futures_global_spot_em_df = ak.futures_global_spot_em()
print(futures_global_spot_em_df)
```

**标签**: futures, global, 行情, 期货数据, 期货, spot, em, 实时

---

#### ak.futures_global_hist_em

- **描述**: 东方财富网-行情中心-期货市场-国际期货-历史行情数据
- **数据源**: https://quote.eastmoney.com/globalfuture/HG25J.html
- **使用限制**: 单次返回指定品种的历史数据

**输入参数**:
- `symbol` (str)*: symbol="HG00Y"; 品种代码；可以通过 ak.futures_global_spot_em() 来获取所有可获取历史行情数据的品种代码

**输出字段**:
- `日期` (object): -
- `代码` (object): -
- `名称` (object): -
- `开盘` (float64): -
- `最新价` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `总量` (int64): -
- `涨幅` (float64): 注意单位: %
- `持仓` (object): -
- `日增` (int64): -

**示例代码**:
```python
import akshare as ak

futures_global_hist_em_df = ak.futures_global_hist_em(symbol="HG00Y")
print(futures_global_hist_em_df)
```

**标签**: futures, global, 行情, 期货数据, 期货, 历史, hist, em

---

#### ak.futures_foreign_hist

- **描述**: 新浪财经-期货外盘历史行情数据
- **数据源**: https://finance.sina.com.cn/futuremarket/
- **使用限制**: 单次返回指定品种的历史数据

**输入参数**:
- `symbol` (str)*: symbol="ZSD"; 外盘期货的 **symbol** 可以通过 **ak.hf_subscribe_exchange_symbol()** 获取

**输出字段**:
- `date` (object): 交易日
- `open` (float64): 开盘价
- `high` (float64): 最高价
- `low` (float64): 最低价
- `close` (float64): 收盘价
- `volume` (int64): 成交量

**示例代码**:
```python
import akshare as ak

futures_foreign_hist_df = ak.futures_foreign_hist(symbol="ZSD")
print(futures_foreign_hist_df)
```

**标签**: futures, 行情, 期货数据, 历史, hist, foreign, 期货

---

#### ak.futures_foreign_detail

- **描述**: 新浪财经-期货外盘期货合约详情
- **数据源**: https://finance.sina.com.cn/futuremarket/
- **使用限制**: 单次返回指定品种的合约详情数据

**输入参数**:
- `symbol` (str)*: symbol="ZSD"; 外盘期货的 **symbol** 可以通过 **hf_subscribe_exchange_symbol** 获取

**输出字段**:
- `交易品种` (str): -
- `最小变动价位` (str): -
- `交易时间` (str): -
- `交易代码` (str): -
- `交易单位` (str): -
- `涨跌停板幅度` (str): -
- `交割品级` (str): -
- `上市交易所` (str): -
- `报价单位` (str): -
- `合约交割月份` (str): -
- `交割地点` (str): -
- `附加信息` (str): -

**示例代码**:
```python
import akshare as ak
futures_foreign_detail_df = ak.futures_foreign_detail(symbol="ZSD")
print(futures_foreign_detail_df)
```

**标签**: 期货数据, 期货, futures, foreign, detail

---

#### ak.futures_settlement_price_sgx

- **描述**: 新加坡交易所-衍生品-历史数据-历史结算价格; 数据于下个工作日新加坡时间下午 2 点起提供
- **数据源**: https://www.sgx.com/zh-hans/research-education/derivatives
- **使用限制**: 单次获取指定交易日前一日的所有期货品种的结算价数据; 只能获取过去 60 个交易日内的数据; 由于国内网络限制, 请使用代理访问

**输入参数**:
- `date` (str)*: date="20231107"; 交易日

**输出字段**:
- `DATE` (int64): 日期
- `COM` (object): 品种代码
- `COM_MM` (int64): 品种到期月份
- `COM_YY` (int64): 品种年份
- `OPEN` (float64): 开盘价
- `HIGH` (float64): 最高价
- `LOW` (float64): 最低价
- `CLOSE` (float64): 收盘价
- `SETTLE` (float64): 结算价
- `VOLUME` (int64): 交易量
- `OINT` (int64): 未平仓合约
- `SERIES` (object): 合约代码

**示例代码**:
```python
import akshare as ak

futures_settlement_price_sgx_df = ak.futures_settlement_price_sgx(date="20231108")
print(futures_settlement_price_sgx_df)
```

**标签**: sgx, settlement, 历史, price, futures, 期货数据

---

#### ak.futures_main_sina

- **描述**: 新浪财经-期货-主力连续合约历史数据
- **数据源**: https://vip.stock.finance.sina.com.cn/quotes_service/view/qihuohangqing.html#titlePos_0
- **使用限制**: 单次返回单个期货品种的主力连续合约的日频历史数据

**输入参数**:
- `symbol` (str)*: symbol="IF0"; 请参考 **新浪连续合约品种一览表**, 也可通过 **ak.futures_display_main_sina()** 获取
- `start_date` (str)*: start_date="19900101";
- `end_date` (str)*: end_date="22220101";

**输出字段**:
- `日期` (object): -
- `开盘价` (int64): -
- `最高价` (int64): -
- `最低价` (int64): -
- `收盘价` (int64): -
- `成交量` (int64): 注意单位
- `持仓量` (int64): 注意单位
- `动态结算价` (int64): -

**示例代码**:
```python
import akshare as ak

futures_main_sina_hist = ak.futures_main_sina(symbol="V0", start_date="20200101", end_date="20220101")
print(futures_main_sina_hist)
```

**标签**: 期货数据, main, 历史, futures, sina, 期货

---

#### ak.futures_contract_detail

- **描述**: 新浪财经-期货-期货合约详情数据
- **数据源**: https://finance.sina.com.cn/futures/quotes/V2101.shtml
- **使用限制**: 单次返回指定 symbol 的合约详情数据

**输入参数**:
- `symbol` (str)*: symbol='AP2101'; 请参考**新浪连续合约品种一览表**, 也可通过 **ak.futures_display_main_sina()** 获取

**输出字段**:
- `item` (object): 合约具体的项目
- `value` (object): 合约具体的项目值

**示例代码**:
```python
import akshare as ak

futures_contract_detail_df = ak.futures_contract_detail(symbol='V2001')
print(futures_contract_detail_df)
```

**标签**: detail, 期货数据, contract, futures, 期货

---

#### ak.futures_index_ccidx

- **描述**: 中证商品指数
- **数据源**: http://www.ccidx.com/index.html
- **使用限制**: 单次返回指定 symbol 的指数日频率数据

**输入参数**:
- `symbol` (str)*: symbol="中证商品期货指数"; choice of {"中证商品期货指数", "中证商品期货价格指数", }

**输出字段**:
- `日期` (object): -
- `指数代码` (object): -
- `收盘点位` (float64): -
- `结算点位` (float64): -
- `涨跌` (float64): -
- `涨跌幅` (float64): -

**示例代码**:
```python
import akshare as ak

futures_index_ccidx_df = ak.futures_index_ccidx(symbol="中证商品期货指数")
print(futures_index_ccidx_df)
```

**标签**: ccidx, index, 指数, futures, 期货数据

---

#### ak.futures_index_min_ccidx

- **描述**: 中证商品指数-分时数据
- **数据源**: http://www.ccidx.com/index.html
- **使用限制**: 单次返回指定 symbol 的指数分时数据

**输入参数**:
- `symbol` (str)*: symbol="中证监控油脂油料期货指数"; choice of {"中证商品期货指数", "中证商品期货价格指数", "中证监控油脂油料期货指数", "中证监控软商品期货指数",  "中证监控能化期货指数", "中证监控钢铁期货指数"}

**输出字段**:
- `datetime` (object): 
- `value` (object): 最新价

**示例代码**:
```python
import akshare as ak

futures_index_min_ccidx_df = ak.futures_index_min_ccidx(symbol="中证商品期货指数")
print(futures_index_min_ccidx_df)
```

**标签**: ccidx, 期货数据, index, 指数, futures, min

---

#### ak.futures_spot_stock

- **描述**: 东方财富网-数据中心-现货与股票
- **数据源**: https://data.eastmoney.com/ifdata/xhgp.html
- **使用限制**: 单次返回指定 indicator 的所有数据

**输入参数**:
- `symbol` (str)*: symbol="能源"; choice of {'能源', '化工', '塑料', '纺织', '有色', '钢铁', '建材', '农副'}

**输出字段**:
- `商品名称` (object): -
- `近5月` (float64): 注意: 具体的日期
- `近4月` (float64): 注意: 具体的日期
- `近3月` (float64): 注意: 具体的日期
- `近2月` (float64): 注意: 具体的日期
- `近1月` (float64): 注意: 具体的日期
- `最新价` (float64): -
- `近半年涨跌幅` (float64): 注意单位: %
- `生产商` (object): 注意: 字符串组成
- `下游用户` (object): 注意: 字符串组成

**示例代码**:
```python
import akshare as ak

futures_spot_stock_df = ak.futures_spot_stock(symbol="能源")
print(futures_spot_stock_df)
```

**标签**: futures, 期货数据, stock, spot, 股票

---

#### ak.futures_comex_inventory

- **描述**: 东方财富网-数据中心-期货期权-COMEX 库存数据
- **数据源**: https://data.eastmoney.com/pmetal/comex/by.html
- **使用限制**: 单次返回指定 symbol 的所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="黄金"; choice of {"黄金", "白银"}

**输出字段**:
- `序号` (int64): -
- `日期` (object): -
- `COMEX{symbol}库存量-吨` (float64): 注意单位: 盎司
- `COMEX{symbol}库存量-盎司` (float64): 注意单位: 吨

**示例代码**:
```python
import akshare as ak

futures_comex_inventory_df = ak.futures_comex_inventory(symbol="黄金")
print(futures_comex_inventory_df)
```

**标签**: 期货数据, comex, inventory, futures, 期货

---

#### ak.futures_hog_core

- **描述**: 玄田数据-核心数据
- **数据源**: https://zhujia.zhuwang.com.cn
- **使用限制**: 单次返回指定 symbol 的所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="外三元"; choice of {"外三元", "内三元", "土杂猪"}

**输出字段**:
- `date` (object): -
- `value` (float64): -

**示例代码**:
```python
import akshare as ak

futures_hog_core_df = ak.futures_hog_core(symbol="外三元")
print(futures_hog_core_df)
```

**标签**: core, 期货数据, hog, futures

---

#### ak.futures_hog_cost

- **描述**: 玄田数据-成本维度
- **数据源**: https://zhujia.zhuwang.com.cn
- **使用限制**: 单次返回指定 symbol 的所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="玉米"; choice of {"玉米", "豆粕", "二元母猪价格", "仔猪价格"}

**输出字段**:
- `date` (object): -
- `value` (float64): -

**示例代码**:
```python
import akshare as ak

futures_hog_cost_df = ak.futures_hog_cost(symbol="玉米")
print(futures_hog_cost_df)
```

**标签**: cost, 期货数据, hog, futures

---

#### ak.futures_hog_supply

- **描述**: 玄田数据-供应维度
- **数据源**: https://zhujia.zhuwang.com.cn
- **使用限制**: 单次返回指定 symbol 的所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="玉米"; choice of {"猪肉批发价", "储备冻猪肉", "饲料原料数据", "白条肉", "生猪产能", "育肥猪", "肉类价格指数", "猪粮比价"}

**输出字段**:
- `date` (object): -
- `value` (float64): -

**示例代码**:
```python
import akshare as ak

futures_hog_supply_df = ak.futures_hog_supply(symbol="猪肉批发价")
print(futures_hog_supply_df)
```

**标签**: supply, 期货数据, hog, futures

---

#### ak.index_hog_spot_price

- **描述**: 行情宝-生猪市场价格指数
- **数据源**: https://hqb.nxin.com/pigindex/index.shtml
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `指数` (float64): -
- `4个月均线` (float64): -
- `6个月均线` (float64): -
- `12个月均线` (float64): -
- `预售均价` (float64): 注意单位: 元/公斤
- `成交均价` (float64): 注意单位: 元/公斤
- `成交均重` (int64): 注意单位: kg

**示例代码**:
```python
import akshare as ak

index_hog_spot_price_df = ak.index_hog_spot_price()
print(index_hog_spot_price_df)
```

**标签**: 行情, index, 指数, price, spot, 期货数据, hog

---

#### ak.futures_news_shmet

- **描述**: 上海金属网-快讯
- **数据源**: https://www.shmet.com/newsFlash/newsFlash.html?searchKeyword=
- **使用限制**: 指定 symbol 的数据

**输入参数**:
- `symbol` (str)*: symbol="全部"; choice of {"全部", "要闻", "VIP", "财经", "铜", "铝", "铅", "锌", "镍", "锡", "贵金属", "小金属"}

**输出字段**:
- `发布时间` (object): -
- `内容` (object): -

**示例代码**:
```python
import akshare as ak

futures_news_shmet_df = ak.futures_news_shmet(symbol="铜")
print(futures_news_shmet_df)
```

**标签**: shmet, news, 期货数据, futures

---

### 股票数据 (357 个API)

#### ak.stock_sse_summary

- **描述**: 上海证券交易所-股票数据总貌
- **数据源**: http://www.sse.com.cn/market/stockdata/statistic/
- **使用限制**: 单次返回最近交易日的股票数据总貌(当前交易日的数据需要交易所收盘后统计)

**输入参数**:
- `-` (-): -

**输出字段**:
- `项目` (object): -
- `股票` (object): -
- `科创板` (object): -
- `主板` (object): -

**示例代码**:
```python
import akshare as ak

stock_sse_summary_df = ak.stock_sse_summary()
print(stock_sse_summary_df)
```

**标签**: summary, sse, stock, 股票数据, 股票

---

#### ak.stock_szse_summary

- **描述**: 深圳证券交易所-市场总貌-证券类别统计
- **数据源**: http://www.szse.cn/market/overview/index.html
- **使用限制**: 单次返回指定 date 的市场总貌数据-证券类别统计(当前交易日的数据需要交易所收盘后统计)

**输入参数**:
- `date` (str)*: date="20200619"; 当前交易日的数据需要交易所收盘后统计

**输出字段**:
- `证券类别` (object): -
- `数量` (int64): 注意单位: 只
- `成交金额` (float64): 注意单位: 元
- `总市值` (float64): -
- `流通市值` (float64): -

**示例代码**:
```python
import akshare as ak

stock_szse_summary_df = ak.stock_szse_summary(date="20200619")
print(stock_szse_summary_df)
```

**标签**: szse, stock, summary, 股票数据

---

#### ak.stock_szse_area_summary

- **描述**: 深圳证券交易所-市场总貌-地区交易排序
- **数据源**: http://www.szse.cn/market/overview/index.html
- **使用限制**: 单次返回指定 date 的市场总貌数据-地区交易排序数据

**输入参数**:
- `date` (str)*: date="202203"; 年月

**输出字段**:
- `序号` (int64): -
- `地区` (object): -
- `总交易额` (float64): 注意单位: 元
- `占市场` (float64): 注意单位: %
- `股票交易额` (float64): 注意单位: 元
- `基金交易额` (float64): 注意单位: 元
- `债券交易额` (float64): 注意单位: 元

**示例代码**:
```python
import akshare as ak

stock_szse_area_summary_df = ak.stock_szse_area_summary(date="202412")
print(stock_szse_area_summary_df)
```

**标签**: summary, stock, area, szse, 股票数据

---

#### ak.stock_szse_sector_summary

- **描述**: 深圳证券交易所-统计资料-股票行业成交数据
- **数据源**: http://docs.static.szse.cn/www/market/periodical/month/W020220511355248518608.html
- **使用限制**: 单次返回指定 symbol 和 date 的统计资料-股票行业成交数据

**输入参数**:
- `symbol` (str)*: symbol="当月"; choice of {"当月", "当年"}
- `date` (str)*: date="202501"; 年月

**输出字段**:
- `项目名称` (object): -
- `项目名称-英文` (object): -
- `交易天数` (int64): -
- `成交金额-人民币元` (int64): 
- `成交金额-占总计` (float64): 注意单位: %
- `成交股数-股数` (int64): -
- `成交股数-占总计` (float64): 注意单位: %
- `成交笔数-笔` (int64): -
- `成交笔数-占总计` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_szse_sector_summary_df = ak.stock_szse_sector_summary(symbol="当年", date="202501")
print(stock_szse_sector_summary_df)
```

**标签**: summary, stock, szse, 股票数据, sector, 股票

---

#### ak.stock_sse_deal_daily

- **描述**: 上海证券交易所-数据-股票数据-成交概况-股票成交概况-每日股票情况
- **数据源**: http://www.sse.com.cn/market/stockdata/overview/day/
- **使用限制**: 单次返回指定日期的每日概况数据, 当前交易日数据需要在收盘后获取; 注意仅支持获取在 20211227（包含）之后的数据

**输入参数**:
- `date` (str)*: date="20250221"; 当前交易日的数据需要交易所收盘后统计; 注意仅支持获取在 20211227（包含）之后的数据

**输出字段**:
- `单日情况` (object): 包含了网页所有字段
- `股票` (float64): -
- `主板A` (float64): -
- `主板B` (float64): -
- `科创板` (float64): -
- `股票回购` (float64): -

**示例代码**:
```python
import akshare as ak

stock_sse_deal_daily_df = ak.stock_sse_deal_daily(date="20250221")
print(stock_sse_deal_daily_df)
```

**标签**: sse, stock, deal, daily, 股票数据, 股票

---

#### ak.stock_individual_info_em

- **描述**: 东方财富-个股-股票信息
- **数据源**: http://quote.eastmoney.com/concept/sh603777.html?from=classic
- **使用限制**: 单次返回指定 symbol 的个股信息

**输入参数**:
- `symbol` (str)*: symbol="603777"; 股票代码
- `timeout` (float)*: timeout=None; 默认不设置超时参数

**输出字段**:
- `item` (object): -
- `value` (object): -

**示例代码**:
```python
import akshare as ak

stock_individual_info_em_df = ak.stock_individual_info_em(symbol="000001")
print(stock_individual_info_em_df)
```

**标签**: 股票, stock, info, 股票数据, individual, em

---

#### ak.stock_individual_basic_info_xq

- **描述**: 雪球财经-个股-公司概况-公司简介
- **数据源**: https://xueqiu.com/snowman/S/SH601127/detail#/GSJJ
- **使用限制**: 单次返回指定 symbol 的个股信息

**输入参数**:
- `symbol` (str)*: symbol="SH601127"; 股票代码
- `token` (str)*: token=None;
- `timeout` (float)*: timeout=None; 默认不设置超时参数

**输出字段**:
- `item` (object): -
- `value` (object): -

**示例代码**:
```python
import akshare as ak

stock_individual_basic_info_xq_df = ak.stock_individual_basic_info_xq(symbol="SH601127")
print(stock_individual_basic_info_xq_df)
```

**标签**: xq, stock, basic, info, 股票数据, individual

---

#### ak.stock_bid_ask_em

- **描述**: 东方财富-行情报价
- **数据源**: https://quote.eastmoney.com/sz000001.html
- **使用限制**: 单次返回指定股票的行情报价数据

**输入参数**:
- `symbol` (str)*: symbol="000001"; 股票代码

**输出字段**:
- `item` (object): -
- `value` (float64): -

**示例代码**:
```python
import akshare as ak

stock_bid_ask_em_df = ak.stock_bid_ask_em(symbol="000001")
print(stock_bid_ask_em_df)
```

**标签**: 行情, stock, ask, 股票数据, bid, em

---

#### ak.stock_zh_a_spot_em

- **描述**: 东方财富网-沪深京 A 股-实时行情数据
- **数据源**: https://quote.eastmoney.com/center/gridlist.html#hs_a_board
- **使用限制**: 单次返回所有沪深京 A 股上市公司的实时行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `涨跌额` (float64): -
- `成交量` (float64): 注意单位: 手
- `成交额` (float64): 注意单位: 元
- `振幅` (float64): 注意单位: %
- `最高` (float64): -
- `最低` (float64): -
- `今开` (float64): -
- `昨收` (float64): -
- `量比` (float64): -
- `换手率` (float64): 注意单位: %
- `市盈率-动态` (float64): -
- `市净率` (float64): -
- `总市值` (float64): 注意单位: 元
- `流通市值` (float64): 注意单位: 元
- `涨速` (float64): -
- `5分钟涨跌` (float64): 注意单位: %
- `60日涨跌幅` (float64): 注意单位: %
- `年初至今涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_zh_a_spot_em_df = ak.stock_zh_a_spot_em()
print(stock_zh_a_spot_em_df)
```

**标签**: zh, 行情, stock, 股票数据, spot, em, 实时

---

#### ak.stock_sh_a_spot_em

- **描述**: 东方财富网-沪 A 股-实时行情数据
- **数据源**: http://quote.eastmoney.com/center/gridlist.html#sh_a_board
- **使用限制**: 单次返回所有沪 A 股上市公司的实时行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `涨跌额` (float64): -
- `成交量` (float64): 注意单位: 手
- `成交额` (float64): 注意单位: 元
- `振幅` (float64): 注意单位: %
- `最高` (float64): -
- `最低` (float64): -
- `今开` (float64): -
- `昨收` (float64): -
- `量比` (float64): -
- `换手率` (float64): 注意单位: %
- `市盈率-动态` (float64): -
- `市净率` (float64): -
- `总市值` (float64): 注意单位: 元
- `流通市值` (float64): 注意单位: 元
- `涨速` (float64): -
- `5分钟涨跌` (float64): 注意单位: %
- `60日涨跌幅` (float64): 注意单位: %
- `年初至今涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_sh_a_spot_em_df = ak.stock_sh_a_spot_em()
print(stock_sh_a_spot_em_df)
```

**标签**: 行情, stock, sh, 股票数据, spot, em, 实时

---

#### ak.stock_sz_a_spot_em

- **描述**: 东方财富网-深 A 股-实时行情数据
- **数据源**: http://quote.eastmoney.com/center/gridlist.html#sz_a_board
- **使用限制**: 单次返回所有深 A 股上市公司的实时行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `涨跌额` (float64): -
- `成交量` (float64): 注意单位: 手
- `成交额` (float64): 注意单位: 元
- `振幅` (float64): 注意单位: %
- `最高` (float64): -
- `最低` (float64): -
- `今开` (float64): -
- `昨收` (float64): -
- `量比` (float64): -
- `换手率` (float64): 注意单位: %
- `市盈率-动态` (float64): -
- `市净率` (float64): -
- `总市值` (float64): 注意单位: 元
- `流通市值` (float64): 注意单位: 元
- `涨速` (float64): -
- `5分钟涨跌` (float64): 注意单位: %
- `60日涨跌幅` (float64): 注意单位: %
- `年初至今涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_sz_a_spot_em_df = ak.stock_sz_a_spot_em()
print(stock_sz_a_spot_em_df)
```

**标签**: 行情, stock, spot, sz, 股票数据, em, 实时

---

#### ak.stock_bj_a_spot_em

- **描述**: 东方财富网-京 A 股-实时行情数据
- **数据源**: http://quote.eastmoney.com/center/gridlist.html#bj_a_board
- **使用限制**: 单次返回所有京 A 股上市公司的实时行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `涨跌额` (float64): -
- `成交量` (float64): 注意单位: 手
- `成交额` (float64): 注意单位: 元
- `振幅` (float64): 注意单位: %
- `最高` (float64): -
- `最低` (float64): -
- `今开` (float64): -
- `昨收` (float64): -
- `量比` (float64): -
- `换手率` (float64): 注意单位: %
- `市盈率-动态` (float64): -
- `市净率` (float64): -
- `总市值` (float64): 注意单位: 元
- `流通市值` (float64): 注意单位: 元
- `涨速` (float64): -
- `5分钟涨跌` (float64): 注意单位: %
- `60日涨跌幅` (float64): 注意单位: %
- `年初至今涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_bj_a_spot_em_df = ak.stock_bj_a_spot_em()
print(stock_bj_a_spot_em_df)
```

**标签**: 行情, stock, 股票数据, spot, bj, em, 实时

---

#### ak.stock_new_a_spot_em

- **描述**: 东方财富网-新股-实时行情数据
- **数据源**: http://quote.eastmoney.com/center/gridlist.html#newshares
- **使用限制**: 单次返回所有新股上市公司的实时行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `涨跌额` (float64): -
- `成交量` (float64): 注意单位: 手
- `成交额` (float64): 注意单位: 元
- `振幅` (float64): 注意单位: %
- `最高` (float64): -
- `最低` (float64): -
- `今开` (float64): -
- `昨收` (float64): -
- `量比` (float64): -
- `换手率` (float64): 注意单位: %
- `市盈率-动态` (float64): -
- `市净率` (float64): -
- `上市时间` (object): -
- `总市值` (float64): 注意单位: 元
- `流通市值` (float64): 注意单位: 元
- `涨速` (float64): -
- `5分钟涨跌` (float64): 注意单位: %
- `60日涨跌幅` (float64): 注意单位: %
- `年初至今涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_new_a_spot_em_df = ak.stock_new_a_spot_em()
print(stock_new_a_spot_em_df)
```

**标签**: 行情, stock, new, 股票数据, spot, em, 实时

---

#### ak.stock_cy_a_spot_em

- **描述**: 东方财富网-创业板-实时行情
- **数据源**: https://quote.eastmoney.com/center/gridlist.html#gem_board
- **使用限制**: 单次返回所有创业板的实时行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `涨跌额` (float64): -
- `成交量` (float64): 注意单位: 手
- `成交额` (float64): 注意单位: 元
- `振幅` (float64): 注意单位: %
- `最高` (float64): -
- `最低` (float64): -
- `今开` (float64): -
- `昨收` (float64): -
- `量比` (float64): -
- `换手率` (float64): 注意单位: %
- `市盈率-动态` (float64): -
- `市净率` (float64): -
- `总市值` (float64): 注意单位: 元
- `流通市值` (float64): 注意单位: 元
- `涨速` (float64): -
- `5分钟涨跌` (float64): 注意单位: %
- `60日涨跌幅` (float64): 注意单位: %
- `年初至今涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_cy_a_spot_em_df = ak.stock_cy_a_spot_em()
print(stock_cy_a_spot_em_df)
```

**标签**: 行情, stock, cy, 股票数据, spot, em, 实时

---

#### ak.stock_kc_a_spot_em

- **描述**: 东方财富网-科创板-实时行情
- **数据源**: http://quote.eastmoney.com/center/gridlist.html#kcb_board
- **使用限制**: 单次返回所有科创板的实时行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `涨跌额` (float64): -
- `成交量` (float64): 注意单位: 手
- `成交额` (float64): 注意单位: 元
- `振幅` (float64): 注意单位: %
- `最高` (float64): -
- `最低` (float64): -
- `今开` (float64): -
- `昨收` (float64): -
- `量比` (float64): -
- `换手率` (float64): 注意单位: %
- `市盈率-动态` (float64): -
- `市净率` (float64): -
- `总市值` (float64): 注意单位: 元
- `流通市值` (float64): 注意单位: 元
- `涨速` (float64): -
- `5分钟涨跌` (float64): 注意单位: %
- `60日涨跌幅` (float64): 注意单位: %
- `年初至今涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_kc_a_spot_em_df = ak.stock_kc_a_spot_em()
print(stock_kc_a_spot_em_df)
```

**标签**: kc, stock, 行情, 股票数据, spot, em, 实时

---

#### ak.stock_zh_ab_comparison_em

- **描述**: 东方财富网-行情中心-沪深京个股-AB股比价-全部AB股比价
- **数据源**: https://quote.eastmoney.com/center/gridlist.html#ab_comparison
- **使用限制**: 单次返回全部 AB 股比价的实时行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `B股代码` (object): -
- `B股名称` (object): -
- `最新价B` (float64): -
- `涨跌幅B` (float64): -
- `A股代码` (object): -
- `A股名称` (object): -
- `最新价A` (float64): -
- `涨跌幅A` (float64): -
- `比价` (float64): -

**示例代码**:
```python
import akshare as ak

stock_zh_ab_comparison_em_df = ak.stock_zh_ab_comparison_em()
print(stock_zh_ab_comparison_em_df)
```

**标签**: zh, 行情, stock, ab, B股, comparison, 股票数据, em

---

#### ak.stock_zh_a_spot

- **描述**: 新浪财经-沪深京 A 股数据, 重复运行本函数会被新浪暂时封 IP, 建议增加时间间隔
- **数据源**: https://vip.stock.finance.sina.com.cn/mkt/#hs_a
- **使用限制**: 单次返回沪深京 A 股上市公司的实时行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌额` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `买入` (float64): -
- `卖出` (float64): -
- `昨收` (float64): -
- `今开` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `成交量` (float64): 注意单位: 股
- `成交额` (float64): 注意单位: 元
- `时间戳` (object): -

**示例代码**:
```python
import akshare as ak

stock_zh_a_spot_df = ak.stock_zh_a_spot()
print(stock_zh_a_spot_df)
```

**标签**: stock, zh, 股票数据, spot

---

#### ak.stock_individual_spot_xq

- **描述**: 雪球-行情中心-个股
- **数据源**: https://xueqiu.com/S/SH513520
- **使用限制**: 单次获取指定 symbol 的最新行情数据

**输入参数**:
- `symbol` (str)*: symbol="SH600000"; 证券代码，可以是 A 股个股代码，A 股场内基金代码，A 股指数，美股代码, 美股指数
- `token` (float)*: token=None; 默认不设置token
- `timeout` (float)*: timeout=None; 默认不设置超时参数

**输出字段**:
- `item` (object): -
- `value` (object): -

**示例代码**:
```python
import akshare as ak

stock_individual_spot_xq_df = ak.stock_individual_spot_xq(symbol="SH600000")
print(stock_individual_spot_xq_df)
```

**标签**: xq, stock, 股票数据, spot, individual, 行情

---

#### ak.stock_zh_a_hist

- **描述**: 东方财富-沪深京 A 股日频率数据; 历史数据按日频率更新, 当日收盘价请在收盘后获取
- **数据源**: https://quote.eastmoney.com/concept/sh603777.html?from=classic(示例)
- **使用限制**: 单次返回指定沪深京 A 股上市公司、指定周期和指定日期间的历史行情日频率数据

**输入参数**:
- `symbol` (str)*: symbol='603777'; 股票代码可以在 **ak.stock_zh_a_spot_em()** 中获取
- `period` (str)*: period='daily'; choice of {'daily', 'weekly', 'monthly'}
- `start_date` (str)*: start_date='20210301'; 开始查询的日期
- `end_date` (str)*: end_date='20210616'; 结束查询的日期
- `adjust` (str)*: 默认返回不复权的数据; qfq: 返回前复权后的数据; hfq: 返回后复权后的数据
- `timeout` (float)*: timeout=None; 默认不设置超时参数

**输出字段**:
- `日期` (object): 交易日
- `股票代码` (object): 不带市场标识的股票代码
- `开盘` (float64): 开盘价
- `收盘` (float64): 收盘价
- `最高` (float64): 最高价
- `最低` (float64): 最低价
- `成交量` (int64): 注意单位: 手
- `成交额` (float64): 注意单位: 元
- `振幅` (float64): 注意单位: %
- `涨跌幅` (float64): 注意单位: %
- `涨跌额` (float64): 注意单位: 元
- `换手率` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_zh_a_hist_df = ak.stock_zh_a_hist(symbol="000001", period="daily", start_date="20170301", end_date='20240528', adjust="")
print(stock_zh_a_hist_df)
```

**标签**: zh, stock, 历史, 股票数据, hist

---

#### ak.stock_zh_a_daily

- **描述**: 新浪财经-沪深京 A 股的数据, 历史数据按日频率更新; 注意其中的 **sh689009** 为 CDR, 请 通过 **ak.stock_zh_a_cdr_daily** 接口获取
- **数据源**: https://finance.sina.com.cn/realstock/company/sh600006/nc.shtml(示例)
- **使用限制**: 单次返回指定沪深京 A 股上市公司指定日期间的历史行情日频率数据, 多次获取容易封禁 IP

**输入参数**:
- `symbol` (str)*: symbol='sh600000'; 股票代码可以在 **ak.stock_zh_a_spot()** 中获取
- `start_date` (str)*: start_date='20201103'; 开始查询的日期
- `end_date` (str)*: end_date='20201116'; 结束查询的日期
- `adjust` (str)*: 默认返回不复权的数据; qfq: 返回前复权后的数据; hfq: 返回后复权后的数据; hfq-factor: 返回后复权因子; qfq-factor: 返回前复权因子

**输出字段**:
- `date` (object): 交易日
- `open` (float64): 开盘价
- `high` (float64): 最高价
- `low` (float64): 最低价
- `close` (float64): 收盘价
- `volume` (float64): 成交量; 注意单位: 股
- `amount` (float64): 成交额; 注意单位: 元
- `outstanding_share` (float64): 流动股本; 注意单位: 股
- `turnover` (float64): 换手率=成交量/流动股本

**示例代码**:
```python
import akshare as ak

stock_zh_a_daily_qfq_df = ak.stock_zh_a_daily(symbol="sz000001", start_date="19910403", end_date="20231027", adjust="qfq")
print(stock_zh_a_daily_qfq_df)
```

**标签**: zh, stock, 历史, daily, 股票数据

---

#### ak.stock_zh_a_hist_tx

- **描述**: 腾讯证券-日频-股票历史数据; 历史数据按日频率更新, 当日收盘价请在收盘后获取
- **数据源**: https://gu.qq.com/sh000919/zs
- **使用限制**: 单次返回指定沪深京 A 股上市公司、指定周期和指定日期间的历史行情日频率数据

**输入参数**:
- `symbol` (str)*: symbol='sz000001'; 带市场标识
- `start_date` (str)*: start_date='19000101'; 开始查询的日期
- `end_date` (str)*: end_date='20500101'; 结束查询的日期
- `adjust` (str)*: 默认返回不复权的数据; qfq: 返回前复权后的数据; hfq: 返回后复权后的数据
- `timeout` (float)*: timeout=None; 默认不设置超时参数

**输出字段**:
- `date` (object): 交易日
- `open` (float64): 开盘价
- `close` (float64): 收盘价
- `high` (float64): 最高价
- `low` (float64): 最低价
- `amount` (int64): 注意单位: 手

**示例代码**:
```python
import akshare as ak

stock_zh_a_hist_tx_df = ak.stock_zh_a_hist_tx(symbol="sz000001", start_date="20200101", end_date="20231027", adjust="")
print(stock_zh_a_hist_tx_df)
```

**标签**: zh, stock, 历史, 股票数据, hist, 股票, tx

---

#### ak.stock_zh_a_minute

- **描述**: 新浪财经-沪深京 A 股股票或者指数的分时数据，目前可以获取 1, 5, 15, 30, 60 分钟的数据频率, 可以指定是否复权
- **数据源**: http://finance.sina.com.cn/realstock/company/sh600519/nc.shtml
- **使用限制**: 单次返回指定股票或指数的指定频率的最近交易日的历史分时行情数据; 注意调用频率

**输入参数**:
- `symbol` (str)*: symbol='sh000300'; 同日频率数据接口
- `period` (str)*: period='1'; 获取 1, 5, 15, 30, 60 分钟的数据频率
- `adjust` (str)*: adjust=""; 默认为空: 返回不复权的数据; qfq: 返回前复权后的数据; hfq: 返回后复权后的数据;

**输出字段**:
- `day` (object): -
- `open` (float64): -
- `high` (float64): -
- `low` (float64): -
- `close` (float64): -
- `volume` (float64): -

**示例代码**:
```python
import akshare as ak

stock_zh_a_minute_df = ak.stock_zh_a_minute(symbol='sh600751', period='1', adjust="qfq")
print(stock_zh_a_minute_df)
```

**标签**: zh, minute, stock, 指数, 股票数据, 股票

---

#### ak.stock_zh_a_hist_min_em

- **描述**: 东方财富网-行情首页-沪深京 A 股-每日分时行情; 该接口只能获取近期的分时数据，注意时间周期的设置
- **数据源**: https://quote.eastmoney.com/concept/sh603777.html
- **使用限制**: 单次返回指定股票、频率、复权调整和时间区间的分时数据, 其中 1 分钟数据只返回近 5 个交易日数据且不复权

**输入参数**:
- `symbol` (str)*: symbol='000300'; 股票代码
- `start_date` (str)*: start_date="1979-09-01 09:32:00"; 日期时间; 默认返回所有数据
- `end_date` (str)*: end_date="2222-01-01 09:32:00"; 日期时间; 默认返回所有数据
- `period` (str)*: period='5'; choice of {'1', '5', '15', '30', '60'}; 其中 1 分钟数据返回近 5 个交易日数据且不复权
- `adjust` (str)*: adjust=''; choice of {'', 'qfq', 'hfq'}; '': 不复权, 'qfq': 前复权, 'hfq': 后复权, 其中 1 分钟数据返回近 5 个交易日数据且不复权

**输出字段**:
- `时间` (object): -
- `开盘` (float64): -
- `收盘` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `成交量` (float64): 注意单位: 手
- `成交额` (float64): -
- `均价` (float64): -

**示例代码**:
```python
import akshare as ak

# 注意：该接口返回的数据只有最近一个交易日的有开盘价，其他日期开盘价为 0
stock_zh_a_hist_min_em_df = ak.stock_zh_a_hist_min_em(symbol="000001", start_date="2024-03-20 09:30:00", end_date="2024-03-20 15:00:00", period="1", adjust="")
print(stock_zh_a_hist_min_em_df)
```

**标签**: zh, em, 行情, stock, 股票数据, hist, min

---

#### ak.stock_intraday_em

- **描述**: 东方财富-分时数据
- **数据源**: https://quote.eastmoney.com/f1.html?newcode=0.000001
- **使用限制**: 单次返回指定股票最近一个交易日的分时数据, 包含盘前数据

**输入参数**:
- `symbol` (str)*: symbol="000001"; 股票代码

**输出字段**:
- `时间` (object): -
- `成交价` (float64): -
- `手数` (int64): -
- `买卖盘性质` (object): -

**示例代码**:
```python
import akshare as ak

stock_intraday_em_df = ak.stock_intraday_em(symbol="000001")
print(stock_intraday_em_df)
```

**标签**: intraday, stock, em, 股票数据

---

#### ak.stock_intraday_sina

- **描述**: 新浪财经-日内分时数据
- **数据源**: https://vip.stock.finance.sina.com.cn/quotes_service/view/cn_bill.php?symbol=sz000001
- **使用限制**: 单次返回指定交易日的分时数据；只能获取近期的数据

**输入参数**:
- `symbol` (str)*: symbol="sz000001"; 带市场标识的股票代码
- `date` (str)*: date="20240321"; 交易日

**输出字段**:
- `symbol` (object): -
- `name` (object): -
- `ticktime` (object): -
- `price` (float64): -
- `volume` (int64): 注意单位: 股
- `prev_price` (float64): -
- `kind` (object): D 表示卖盘，表示 是买盘

**示例代码**:
```python
import akshare as ak

stock_intraday_sina_df = ak.stock_intraday_sina(symbol="sz000001", date="20240321")
print(stock_intraday_sina_df)
```

**标签**: sina, intraday, stock, 股票数据

---

#### ak.stock_zh_a_hist_pre_min_em

- **描述**: 东方财富-股票行情-盘前数据
- **数据源**: https://quote.eastmoney.com/concept/sh603777.html
- **使用限制**: 单次返回指定 symbol 的最近一个交易日的股票分钟数据, 包含盘前分钟数据

**输入参数**:
- `symbol` (str)*: symbol="000001"; 股票代码
- `start_time` (str)*: start_time="09:00:00"; 时间; 默认返回所有数据
- `end_time` (str)*: end_time="15:40:00"; 时间; 默认返回所有数据

**输出字段**:
- `时间` (object): -
- `开盘` (float64): -
- `收盘` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `成交量` (float64): 注意单位: 手
- `成交额` (float64): -
- `最新价` (float64): -

**示例代码**:
```python
import akshare as ak

stock_zh_a_hist_pre_min_em_df = ak.stock_zh_a_hist_pre_min_em(symbol="000001", start_time="09:00:00", end_time="15:40:00")
print(stock_zh_a_hist_pre_min_em_df)
```

**标签**: zh, em, 股票, 行情, stock, pre, 股票数据, hist, min

---

#### ak.stock_zh_a_tick_tx

- **描述**: 每个交易日 16:00 提供当日数据; 如遇到数据缺失, 请使用 **ak.stock_zh_a_tick_163()** 接口(注意数据会有一定差异)
- **数据源**: http://gu.qq.com/sz300494/gp/detail(示例)
- **使用限制**: 单次返回最近交易日的历史分笔行情数据

**输入参数**:
- `symbol` (str)*: symbol="sh600000"

**输出字段**:
- `成交时间` (object): -
- `成交价格` (float64): 注意单位: 元
- `价格变动` (float64): 注意单位: 元
- `成交量` (int32): 注意单位: 手
- `成交额` (int32): 注意单位: 元
- `性质` (object): 买卖盘标记

**示例代码**:
```python
import akshare as ak

stock_zh_a_tick_tx_js_df = ak.stock_zh_a_tick_tx_js(symbol="sz000001")
print(stock_zh_a_tick_tx_js_df)
```

**标签**: zh, stock, tick, 股票数据, tx

---

#### ak.stock_zh_a_cdr_daily

- **描述**: 上海证券交易所-科创板-CDR
- **数据源**: https://finance.sina.com.cn/realstock/company/sh689009/nc.shtml
- **使用限制**: 单次返回指定 CDR 的日频率数据, 分钟历史行情数据可以通过 stock_zh_a_minute 获取

**输入参数**:
- `symbol` (str)*: symbol='sh689009'; CDR 股票代码
- `start_date` (str)*: start_date='20201103'
- `end_date` (str)*: end_date='20201116'

**输出字段**:
- `date` (object): 交易日
- `open` (float64): -
- `high` (float64): -
- `low` (float64): -
- `close` (float64): -
- `volume` (float64): 注意单位: 手

**示例代码**:
```python
import akshare as ak

stock_zh_a_cdr_daily_df = ak.stock_zh_a_cdr_daily(symbol='sh689009', start_date='20201103', end_date='20201116')
print(stock_zh_a_cdr_daily_df)
```

**标签**: zh, stock, cdr, daily, 股票数据

---

#### ak.stock_zh_b_spot_em

- **描述**: 东方财富网-实时行情数据
- **数据源**: http://quote.eastmoney.com/center/gridlist.html#hs_b_board
- **使用限制**: 单次返回所有 B 股上市公司的实时行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `涨跌额` (float64): -
- `成交量` (float64): 注意单位: 手
- `成交额` (float64): 注意单位: 元
- `振幅` (float64): 注意单位: %
- `最高` (float64): -
- `最低` (float64): -
- `今开` (float64): -
- `昨收` (float64): -
- `量比` (float64): -
- `换手率` (float64): 注意单位: %
- `市盈率-动态` (float64): -
- `市净率` (float64): -
- `总市值` (float64): 注意单位: 元
- `流通市值` (float64): 注意单位: 元
- `涨速` (float64): -
- `5分钟涨跌` (float64): 注意单位: %
- `60日涨跌幅` (float64): 注意单位: %
- `年初至今涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_zh_b_spot_em_df = ak.stock_zh_b_spot_em()
print(stock_zh_b_spot_em_df)
```

**标签**: zh, 行情, stock, 股票数据, spot, em, 实时

---

#### ak.stock_zh_b_spot

- **描述**: B 股数据是从新浪财经获取的数据, 重复运行本函数会被新浪暂时封 IP, 建议增加时间间隔
- **数据源**: http://vip.stock.finance.sina.com.cn/mkt/#hs_b
- **使用限制**: 单次返回所有 B 股上市公司的实时行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌额` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `买入` (float64): -
- `卖出` (float64): -
- `昨收` (float64): -
- `今开` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `成交量` (float64): 注意单位: 股
- `成交额` (float64): 注意单位: 元

**示例代码**:
```python
import akshare as ak

stock_zh_b_spot_df = ak.stock_zh_b_spot()
print(stock_zh_b_spot_df)
```

**标签**: stock, zh, 股票数据, spot

---

#### ak.stock_zh_b_daily

- **描述**: B 股数据是从新浪财经获取的数据, 历史数据按日频率更新
- **数据源**: https://finance.sina.com.cn/realstock/company/sh900901/nc.shtml
- **使用限制**: 单次返回指定 B 股上市公司指定日期间的历史行情日频率数据

**输入参数**:
- `symbol` (str)*: symbol='sh900901'; 股票代码可以在 **ak.stock_zh_b_spot()** 中获取
- `start_date` (str)*: start_date='20201103'; 开始查询的日期
- `end_date` (str)*: end_date='20201116'; 结束查询的日期
- `adjust` (str)*: 默认返回不复权的数据; qfq: 返回前复权后的数据; hfq: 返回后复权后的数据; hfq-factor: 返回后复权因子; qfq-factor: 返回前复权因子

**输出字段**:
- `date` (object): 交易日
- `close` (float64): 收盘价
- `high` (float64): 最高价
- `low` (float64): 最低价
- `open` (float64): 开盘价
- `volume` (float64): 成交量; 注意单位: 股
- `outstanding_share` (float64): 流动股本; 注意单位: 股
- `turnover` (float64): 换手率=成交量/流动股本

**示例代码**:
```python
import akshare as ak

stock_zh_b_daily_qfq_df = ak.stock_zh_b_daily(symbol="sh900901", start_date="19900103", end_date="20240722", adjust="qfq")
print(stock_zh_b_daily_qfq_df)
```

**标签**: zh, stock, 历史, daily, 股票数据

---

#### ak.stock_zh_b_minute

- **描述**: 新浪财经 B 股股票或者指数的分时数据，目前可以获取 1, 5, 15, 30, 60 分钟的数据频率, 可以指定是否复权
- **数据源**: http://finance.sina.com.cn/realstock/company/sh900901/nc.shtml
- **使用限制**: 单次返回指定股票或指数的指定频率的最近交易日的历史分时行情数据

**输入参数**:
- `symbol` (str)*: symbol='sh900901'; 同日频率数据接口
- `period` (str)*: period='1'; 获取 1, 5, 15, 30, 60 分钟的数据频率
- `adjust` (str)*: adjust=""; 默认为空: 返回不复权的数据; qfq: 返回前复权后的数据; hfq: 返回后复权后的数据;

**输出字段**:
- `day` (object): -
- `open` (float64): -
- `high` (float64): -
- `low` (float64): -
- `close` (float64): -
- `volume` (float64): -

**示例代码**:
```python
import akshare as ak

stock_zh_b_minute_df = ak.stock_zh_b_minute(symbol='sh900901', period='1', adjust="qfq")
print(stock_zh_b_minute_df)
```

**标签**: zh, minute, stock, 指数, 股票数据, 股票

---

#### ak.stock_zh_a_new

- **描述**: 新浪财经-行情中心-沪深股市-次新股
- **数据源**: http://vip.stock.finance.sina.com.cn/mkt/#new_stock
- **使用限制**: 单次返回所有次新股行情数据, 由于次新股名单随着交易日变化而变化，只能获取最近交易日的数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `symbol` (object): 新浪代码
- `code` (object): 股票代码
- `name` (object): 股票简称
- `open` (float64): 开盘价
- `high` (float64): 最高价
- `low` (float64): 最低价
- `volume` (int64): 成交量
- `amount` (int64): 成交额
- `mktcap` (float64): 市值
- `turnoverratio` (float64): 换手率

**示例代码**:
```python
import akshare as ak

stock_zh_a_new_df = ak.stock_zh_a_new()
print(stock_zh_a_new_df)
```

**标签**: zh, stock, new, 股票数据, 行情

---

#### ak.stock_gsrl_gsdt_em

- **描述**: 东方财富网-数据中心-股市日历-公司动态
- **数据源**: https://data.eastmoney.com/gsrl/gsdt.html
- **使用限制**: 单次返回指定交易日的数据

**输入参数**:
- `date` (str)*: date="20230808"; 交易日

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `简称` (object): -
- `事件类型` (object): -
- `具体事项` (object): -
- `交易日` (object): -

**示例代码**:
```python
import akshare as ak

stock_gsrl_gsdt_em_df = ak.stock_gsrl_gsdt_em(date="20230808")
print(stock_gsrl_gsdt_em_df)
```

**标签**: gsrl, stock, gsdt, 股票数据, em

---

#### ak.stock_zh_a_st_em

- **描述**: 东方财富网-行情中心-沪深个股-风险警示板
- **数据源**: https://quote.eastmoney.com/center/gridlist.html#st_board
- **使用限制**: 单次返回当前交易日风险警示板的所有股票的行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `涨跌额` (float64): -
- `成交量` (float64): -
- `成交额` (float64): -
- `振幅` (float64): 注意单位: %
- `最高` (float64): -
- `最低` (float64): -
- `今开` (float64): -
- `昨收` (float64): -
- `量比` (float64): -
- `换手率` (float64): 注意单位: %
- `市盈率-动态` (float64): -
- `市净率` (float64): -

**示例代码**:
```python
import akshare as ak

stock_zh_a_st_em_df = ak.stock_zh_a_st_em()
print(stock_zh_a_st_em_df)
```

**标签**: zh, 行情, stock, 股票数据, st, em

---

#### ak.stock_zh_a_new_em

- **描述**: 东方财富网-行情中心-沪深个股-新股
- **数据源**: https://quote.eastmoney.com/center/gridlist.html#newshares
- **使用限制**: 单次返回当前交易日新股板块的所有股票的行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `涨跌额` (float64): -
- `成交量` (float64): -
- `成交额` (float64): -
- `振幅` (float64): 注意单位: %
- `最高` (float64): -
- `最低` (float64): -
- `今开` (float64): -
- `昨收` (float64): -
- `量比` (float64): -
- `换手率` (float64): 注意单位: %
- `市盈率-动态` (float64): -
- `市净率` (float64): -

**示例代码**:
```python
import akshare as ak

stock_zh_a_new_em_df = ak.stock_zh_a_new_em()
print(stock_zh_a_new_em_df)
```

**标签**: zh, 行情, stock, new, 股票数据, em

---

#### ak.stock_xgsr_ths

- **描述**: 同花顺-数据中心-新股数据-新股上市首日
- **数据源**: https://data.10jqka.com.cn/ipo/xgsr/
- **使用限制**: 单次返回当前交易日的所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `股票代码` (object): -
- `股票简称` (object): -
- `上市日期` (object): -
- `发行价` (float64): -
- `最新价` (float64): -
- `首日开盘价` (float64): -
- `首日收盘价` (float64): -
- `首日最高价` (float64): -
- `首日最低价` (float64): -
- `首日涨跌幅` (float64): -
- `是否破发` (object): -

**示例代码**:
```python
import akshare as ak

stock_xgsr_ths_df = ak.stock_xgsr_ths()
print(stock_xgsr_ths_df)
```

**标签**: xgsr, ths, stock, 股票数据

---

#### ak.stock_ipo_benefit_ths

- **描述**: 同花顺-数据中心-新股数据-IPO受益股
- **数据源**: https://data.10jqka.com.cn/ipo/syg/
- **使用限制**: 单次返回当前交易日的所有数据; 该数据每周更新一次, 返回最近一周的数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `股票代码` (object): -
- `股票简称` (object): -
- `收盘价` (float64): 注意单位: 元
- `涨跌幅` (float64): 注意单位: %
- `市值` (object): 注意单位: 元
- `参股家数` (int64): -
- `投资总额` (object): 注意单位: 元
- `投资占市值比` (float64): 注意单位: %
- `参股对象` (object): -

**示例代码**:
```python
import akshare as ak

stock_ipo_benefit_ths_df = ak.stock_ipo_benefit_ths()
print(stock_ipo_benefit_ths_df)
```

**标签**: ths, stock, ipo, 股票数据, benefit

---

#### ak.stock_zh_a_stop_em

- **描述**: 东方财富网-行情中心-沪深个股-两网及退市
- **数据源**: http://quote.eastmoney.com/center/gridlist.html#staq_net_board
- **使用限制**: 单次返回当前交易日两网及退市的所有股票的行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `涨跌额` (float64): -
- `成交量` (float64): -
- `成交额` (float64): -
- `振幅` (float64): 注意单位: %
- `最高` (float64): -
- `最低` (float64): -
- `今开` (float64): -
- `昨收` (float64): -
- `量比` (float64): -
- `换手率` (float64): 注意单位: %
- `市盈率-动态` (float64): -
- `市净率` (float64): -

**示例代码**:
```python
import akshare as ak

stock_zh_a_stop_em_df = ak.stock_zh_a_stop_em()
print(stock_zh_a_stop_em_df)
```

**标签**: zh, 行情, stock, stop, 股票数据, em

---

#### ak.stock_zh_kcb_spot

- **描述**: 新浪财经-科创板股票实时行情数据
- **数据源**: http://vip.stock.finance.sina.com.cn/mkt/#kcb
- **使用限制**: 单次返回所有科创板上市公司的实时行情数据; 请控制采集的频率, 大量抓取容易封IP

**输入参数**:
- `-` (-): -

**输出字段**:
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌额` (float64): -
- `涨跌幅` (float64): -
- `买入` (float64): -
- `卖出` (float64): -
- `昨收` (float64): -
- `今开` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `成交量` (float64): 注意单位: 股
- `成交额` (float64): 注意单位: 元
- `时点` (object): 注意: 数据获取的时间点
- `市盈率` (float64): -
- `市净率` (float64): -
- `流通市值` (float64): -
- `总市值` (float64): -
- `换手率` (float64): -

**示例代码**:
```python
import akshare as ak

stock_zh_kcb_spot_df = ak.stock_zh_kcb_spot()
print(stock_zh_kcb_spot_df)
```

**标签**: zh, 行情, stock, 股票数据, spot, kcb, 股票, 实时

---

#### ak.stock_zh_kcb_daily

- **描述**: 新浪财经-科创板股票历史行情数据
- **数据源**: https://finance.sina.com.cn/realstock/company/sh688001/nc.shtml(示例)
- **使用限制**: 单次返回指定 symbol 和 adjust 的所有历史行情数据; 请控制采集的频率, 大量抓取容易封IP

**输入参数**:
- `symbol` (str)*: symbol="sh688008"; 带市场标识的股票代码
- `adjust` (str)*: 默认不复权的数据; qfq: 返回前复权后的数据; hfq: 返回后复权后的数据; hfq-factor: 返回后复权因子; qfq-factor: 返回前复权因子

**输出字段**:
- `date` (object): -
- `close` (float64): 收盘价
- `high` (float64): 最高价
- `low` (float64): 最低价
- `open` (float64): 开盘价
- `volume` (float64): 成交量(股)
- `after_volume` (float64): 盘后量; 参见[科创板盘后固定价格交易](http://www.sse.com.cn/lawandrules/sserules/tib/trading/c/4729491.shtml)
- `after_amount` (float64): 盘后额; 参见[科创板盘后固定价格交易](http://www.sse.com.cn/lawandrules/sserules/tib/trading/c/4729491.shtml)
- `outstanding_share` (float64): 流通股本(股)
- `turnover` (float64): 换手率=成交量(股)/流通股本(股)

**示例代码**:
```python
import akshare as ak

stock_zh_kcb_daily_df = ak.stock_zh_kcb_daily(symbol="sh688399", adjust="hfq")
print(stock_zh_kcb_daily_df)
```

**标签**: zh, 行情, stock, 历史, daily, 股票数据, kcb, 股票

---

#### ak.stock_zh_kcb_report_em

- **描述**: 东方财富-科创板报告数据
- **数据源**: https://data.eastmoney.com/notices/kcb.html
- **使用限制**: 单次返回所有科创板上市公司的报告数据

**输入参数**:
- `from_page` (int)*: from_page=1; 始获取的页码
- `to_page` (int)*: to_page=100; 结束获取的页码

**输出字段**:
- `代码` (object): -
- `名称` (object): -
- `公告标题` (object): -
- `公告类型` (object): -
- `公告日期` (object): -
- `公告代码` (object): 本代码可以用来获取公告详情: http://data.eastmoney.com/notices/detail/688595/{替换到此处}.html

**示例代码**:
```python
import akshare as ak

stock_zh_kcb_report_em_df = ak.stock_zh_kcb_report_em(from_page=1, to_page=100)
print(stock_zh_kcb_report_em_df)
```

**标签**: report, zh, stock, 股票数据, kcb, em

---

#### ak.stock_zh_ah_spot_em

- **描述**: 东方财富网-行情中心-沪深港通-AH股比价-实时行情, 延迟 15 分钟更新
- **数据源**: https://quote.eastmoney.com/center/gridlist.html#ah_comparison
- **使用限制**: 单次返回所有 A+H 上市公司的实时行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `名称` (object): -
- `H股代码` (object): -
- `最新价-HKD` (float64): 注意单位: HKD
- `H股-涨跌幅` (float64): 注意单位: %
- `A股代码` (object): -
- `最新价-RMB` (float64): 注意单位: RMB
- `A股-涨跌幅` (float64): 注意单位: %
- `比价` (float64): -
- `溢价` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_zh_ah_spot_em_df = ak.stock_zh_ah_spot_em()
print(stock_zh_ah_spot_em_df)
```

**标签**: zh, em, 行情, stock, 股票数据, spot, ah, 实时

---

#### ak.stock_zh_ah_spot

- **描述**: A+H 股数据是从腾讯财经获取的数据, 延迟 15 分钟更新
- **数据源**: https://stockapp.finance.qq.com/mstats/#mod=list&id=hk_ah&module=HK&type=AH
- **使用限制**: 单次返回所有 A+H 上市公司的实时行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `涨跌额` (float64): -
- `买入` (float64): -
- `卖出` (float64): -
- `成交量` (float64): -
- `成交额` (float64): -
- `今开` (float64): -
- `昨收` (float64): -
- `最高` (float64): -
- `最低` (float64): -

**示例代码**:
```python
import akshare as ak

stock_zh_ah_spot_df = ak.stock_zh_ah_spot()
print(stock_zh_ah_spot_df)
```

**标签**: zh, stock, 股票数据, spot, ah

---

#### ak.stock_zh_ah_daily

- **描述**: 腾讯财经-A+H 股数据
- **数据源**: https://gu.qq.com/hk02359/gp
- **使用限制**: 单次返回指定参数的 A+H 上市公司的历史行情数据

**输入参数**:
- `symbol` (str)*: symbol="02318"; 港股股票代码, 可以通过 **ak.stock_zh_ah_name()** 函数获取
- `start_year` (str)*: start_year="2000"; 开始年份
- `end_year` (str)*: end_year="2019"; 结束年份
- `adjust` (str)*: adjust=""; 默认为空不复权; 'qfq': 前复权, 'hfq': 后复权

**输出字段**:
- `日期` (object): -
- `开盘` (float64): -
- `收盘` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `成交量` (float64): -

**示例代码**:
```python
import akshare as ak

stock_zh_ah_daily_df = ak.stock_zh_ah_daily(symbol="02318", start_year="2022", end_year="2024", adjust="")
print(stock_zh_ah_daily_df)
```

**标签**: zh, stock, daily, 股票数据, ah

---

#### ak.stock_zh_ah_name

- **描述**: A+H 股数据是从腾讯财经获取的数据, 历史数据按日频率更新
- **数据源**: https://stockapp.finance.qq.com/mstats/#mod=list&id=hk_ah&module=HK&type=AH
- **使用限制**: 单次返回所有 A+H 上市公司的代码和名称

**输入参数**:
- `-` (-): -

**输出字段**:
- `代码` (object): -
- `名称` (object): -

**示例代码**:
```python
import akshare as ak

stock_zh_ah_name_df = ak.stock_zh_ah_name()
print(stock_zh_ah_name_df)
```

**标签**: zh, stock, name, 历史, 股票数据, ah

---

#### ak.stock_us_spot_em

- **描述**: 东方财富网-美股-实时行情
- **数据源**: https://quote.eastmoney.com/center/gridlist.html#us_stocks
- **使用限制**: 单次返回美股所有上市公司的实时行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `名称` (object): -
- `最新价` (float64): 注意单位: 美元
- `涨跌额` (float64): 注意单位: 美元
- `涨跌幅` (float64): 注意单位: %
- `开盘价` (float64): 注意单位: 美元
- `最高价` (float64): 注意单位: 美元
- `最低价` (float64): 注意单位: 美元
- `昨收价` (float64): 注意单位: 美元
- `总市值` (float64): 注意单位: 美元
- `市盈率` (float64): -
- `成交量` (float64): -
- `成交额` (float64): 注意单位: 美元
- `振幅` (float64): 注意单位: %
- `换手率` (float64): 注意单位: %
- `代码` (object): 注意: 用来获取历史数据的代码

**示例代码**:
```python
import akshare as ak

stock_us_spot_em_df = ak.stock_us_spot_em()
print(stock_us_spot_em_df)
```

**标签**: 行情, stock, us, 股票数据, spot, em, 实时

---

#### ak.stock_us_spot

- **描述**: 新浪财经-美股; 获取的数据有 15 分钟延迟; 建议使用 ak.stock_us_spot_em() 来获取数据
- **数据源**: https://finance.sina.com.cn/stock/usstock/sector.shtml
- **使用限制**: 单次返回美股所有上市公司的实时行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `-` (-): 新浪默认

**示例代码**:
```python
import akshare as ak

us_stock_current_df = ak.stock_us_spot()
print(us_stock_current_df)
```

**标签**: stock, us, 股票数据, spot

---

#### ak.stock_us_hist

- **描述**: 东方财富网-行情-美股-每日行情
- **数据源**: https://quote.eastmoney.com/us/ENTX.html#fullScreenChart
- **使用限制**: 单次返回指定上市公司的指定 adjust 后的所有历史行情数据；注意其中复权参数是否生效！

**输入参数**:
- `symbol` (str)*: 美股代码, 可以通过 **ak.stock_us_spot_em()** 函数返回所有的 pandas.DataFrame 里面的 `代码` 字段获取
- `period` (str)*: period='daily'; choice of {'daily', 'weekly', 'monthly'}
- `start_date` (str)*: start_date="20210101"
- `end_date` (str)*: end_date="20210601"
- `adjust` (str)*: 默认 adjust="", 则返回未复权的数据; adjust="qfq" 则返回前复权的数据, adjust="hfq" 则返回后复权的数据

**输出字段**:
- `日期` (object): -
- `开盘` (float64): 注意单位: 美元
- `收盘` (float64): 注意单位: 美元
- `最高` (float64): 注意单位: 美元
- `最低` (float64): 注意单位: 美元
- `成交量` (int32): 注意单位: 股
- `成交额` (float64): 注意单位: 美元
- `振幅` (float64): 注意单位: %
- `涨跌幅` (float64): 注意单位: %
- `涨跌额` (float64): 注意单位: 美元
- `换手率` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_us_hist_df = ak.stock_us_hist(symbol='106.TTE', period="daily", start_date="20200101", end_date="20240214", adjust="qfq")
print(stock_us_hist_df)
```

**标签**: stock, us, 股票数据, hist, 行情

---

#### ak.stock_individual_basic_info_us_xq

- **描述**: 雪球-个股-公司概况-公司简介
- **数据源**: https://xueqiu.com/snowman/S/NVDA/detail#/GSJJ
- **使用限制**: 单次返回指定 symbol 的个股信息

**输入参数**:
- `symbol` (str)*: symbol="NVDA"; 股票代码
- `token` (str)*: token=None;
- `timeout` (float)*: timeout=None; 默认不设置超时参数

**输出字段**:
- `item` (object): -
- `value` (object): -

**示例代码**:
```python
import akshare as ak

stock_individual_basic_info_us_xq_df = ak.stock_individual_basic_info_us_xq(symbol="SH601127")
print(stock_individual_basic_info_us_xq_df)
```

**标签**: xq, stock, basic, info, us, 股票数据, individual

---

#### ak.stock_us_hist_min_em

- **描述**: 东方财富网-行情首页-美股-每日分时行情
- **数据源**: https://quote.eastmoney.com/us/ATER.html
- **使用限制**: 单次返回指定上市公司最近 5 个交易日分钟数据, 注意美股数据更新有延时

**输入参数**:
- `symbol` (str)*: symbol="105.ATER"; 美股代码可以通过 **ak.stock_us_spot_em()** 函数返回所有的 pandas.DataFrame 里面的 `代码` 字段获取
- `start_date` (str)*: start_date="1979-09-01 09:32:00"; 日期时间; 默认返回所有数据
- `end_date` (str)*: end_date="2222-01-01 09:32:00"; 日期时间; 默认返回所有数据

**输出字段**:
- `时间` (object): -
- `开盘` (float64): 注意单位: 美元
- `收盘` (float64): 注意单位: 美元
- `最高` (float64): 注意单位: 美元
- `最低` (float64): 注意单位: 美元
- `成交量` (float64): 注意单位: 股
- `成交额` (float64): 注意单位: 美元
- `最新价` (float64): 注意单位: 美元

**示例代码**:
```python
import akshare as ak

stock_us_hist_min_em_df = ak.stock_us_hist_min_em(symbol="105.ATER")
print(stock_us_hist_min_em_df)
```

**标签**: em, 行情, stock, us, 股票数据, hist, min

---

#### ak.stock_us_daily

- **描述**: 美股历史行情数据，设定 adjust="qfq" 则返回前复权后的数据，默认 adjust="", 则返回未复权的数据，历史数据按日频率更新
- **数据源**: http://finance.sina.com.cn/stock/usstock/sector.shtml
- **使用限制**: 单次返回指定上市公司的指定 adjust 后的所有历史行情数据

**输入参数**:
- `symbol` (str)*: 美股代码, 可以通过 **ak.get_us_stock_name()** 函数返回所有美股代码, 由于美股数据量大, 建议按需要获取
- `adjust` (str)*: adjust="qfq" 则返回前复权后的数据，默认 adjust="", 则返回未复权的数据

**输出字段**:
- `date` (datetime64): -
- `open` (float64): 开盘价
- `high` (float64): 最高价
- `low` (float64): 最低价
- `close` (float64): 收盘价
- `volume` (float64): 成交量

**示例代码**:
```python
import akshare as ak

stock_us_daily_df = ak.stock_us_daily(symbol="AAPL", adjust="")
print(stock_us_daily_df)
```

**标签**: stock, 历史, daily, us, 股票数据, 行情

---

#### ak.stock_us_pink_spot_em

- **描述**: 美股粉单市场的实时行情数据
- **数据源**: http://quote.eastmoney.com/center/gridlist.html#us_pinksheet
- **使用限制**: 单次返回指定所有粉单市场的行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `名称` (object): -
- `最新价` (float64): 注意单位: 美元
- `涨跌额` (float64): 注意单位: 美元
- `涨跌幅` (float64): 注意单位: %
- `开盘价` (float64): 注意单位: 美元
- `最高价` (float64): 注意单位: 美元
- `最低价` (float64): 注意单位: 美元
- `昨收价` (float64): 注意单位: 美元
- `总市值` (float64): 注意单位: 美元
- `市盈率` (float64): -
- `代码` (object): 注意: 用来获取历史数据的代码

**示例代码**:
```python
import akshare as ak

stock_us_pink_spot_em_df = ak.stock_us_pink_spot_em()
print(stock_us_pink_spot_em_df)
```

**标签**: 行情, stock, pink, us, 股票数据, spot, em, 实时

---

#### ak.stock_us_famous_spot_em

- **描述**: 美股-知名美股的实时行情数据
- **数据源**: http://quote.eastmoney.com/center/gridlist.html#us_wellknown
- **使用限制**: 单次返回指定 symbol 的行情数据

**输入参数**:
- `symbol` (str)*: symbol="科技类"; choice of {'科技类', '金融类', '医药食品类', '媒体类', '汽车能源类', '制造零售类'}

**输出字段**:
- `序号` (int64): -
- `名称` (object): -
- `最新价` (float64): 注意单位: 美元
- `涨跌额` (float64): 注意单位: 美元
- `涨跌幅` (float64): 注意单位: %
- `开盘价` (float64): 注意单位: 美元
- `最高价` (float64): 注意单位: 美元
- `最低价` (float64): 注意单位: 美元
- `昨收价` (float64): 注意单位: 美元
- `总市值` (float64): 注意单位: 美元
- `市盈率` (float64): -
- `代码` (object): 注意: 用来获取历史数据的代码

**示例代码**:
```python
import akshare as ak

stock_us_famous_spot_em_df = ak.stock_us_famous_spot_em(symbol='科技类')
print(stock_us_famous_spot_em_df)
```

**标签**: 行情, famous, stock, us, 股票数据, spot, em, 实时

---

#### ak.stock_hk_spot_em

- **描述**: 所有港股的实时行情数据; 该数据有 15 分钟延时
- **数据源**: http://quote.eastmoney.com/center/gridlist.html#hk_stocks
- **使用限制**: 单次返回最近交易日的所有港股的数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): 注意单位: 港元
- `涨跌额` (float64): 注意单位: 港元
- `涨跌幅` (float64): 注意单位: %
- `今开` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `昨收` (float64): -
- `成交量` (float64): 注意单位: 股
- `成交额` (float64): 注意单位: 港元

**示例代码**:
```python
import akshare as ak

stock_hk_spot_em_df = ak.stock_hk_spot_em()
print(stock_hk_spot_em_df)
```

**标签**: 行情, stock, hk, 股票数据, spot, em, 实时

---

#### ak.stock_hk_main_board_spot_em

- **描述**: 港股主板的实时行情数据; 该数据有 15 分钟延时
- **数据源**: https://quote.eastmoney.com/center/gridlist.html#hk_mainboard
- **使用限制**: 单次返回港股主板的数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): 注意单位: 港元
- `涨跌额` (float64): 注意单位: 港元
- `涨跌幅` (float64): 注意单位: %
- `今开` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `昨收` (float64): -
- `成交量` (float64): 注意单位: 股
- `成交额` (float64): 注意单位: 港元

**示例代码**:
```python
import akshare as ak

stock_hk_main_board_spot_em_df = ak.stock_hk_main_board_spot_em()
print(stock_hk_main_board_spot_em_df)
```

**标签**: 行情, stock, board, main, hk, 股票数据, spot, em, 实时

---

#### ak.stock_hk_spot

- **描述**: 获取所有港股的实时行情数据 15 分钟延时
- **数据源**: https://vip.stock.finance.sina.com.cn/mkt/#qbgg_hk
- **使用限制**: 单次返回当前时间戳的所有港股的数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期时间` (object): -
- `代码` (object): -
- `中文名称` (object): -
- `英文名称` (object): -
- `交易类型` (object): -
- `最新价` (float64): -
- `涨跌额` (float64): -
- `涨跌幅` (float64): -
- `昨收` (float64): -
- `今开` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `成交量` (float64): -
- `成交额` (float64): -
- `买一` (float64): -
- `卖一` (float64): -

**示例代码**:
```python
import akshare as ak

stock_hk_spot_df = ak.stock_hk_spot()
print(stock_hk_spot_df)
```

**标签**: stock, hk, 股票数据, spot, 行情, 实时

---

#### ak.stock_individual_basic_info_hk_xq

- **描述**: 雪球-个股-公司概况-公司简介
- **数据源**: https://xueqiu.com/S/00700
- **使用限制**: 单次返回指定 symbol 的个股信息

**输入参数**:
- `symbol` (str)*: symbol="02097"; 股票代码
- `token` (str)*: token=None;
- `timeout` (float)*: timeout=None; 默认不设置超时参数

**输出字段**:
- `item` (object): -
- `value` (object): -

**示例代码**:
```python
import akshare as ak

stock_individual_basic_info_hk_xq_df = ak.stock_individual_basic_info_hk_xq(symbol="02097")
print(stock_individual_basic_info_hk_xq_df)
```

**标签**: xq, stock, basic, hk, info, 股票数据, individual

---

#### ak.stock_hk_hist_min_em

- **描述**: 东方财富网-行情首页-港股-每日分时行情
- **数据源**: http://quote.eastmoney.com/hk/00948.html
- **使用限制**: 单次返回指定上市公司最近 5 个交易日分钟数据, 注意港股有延时

**输入参数**:
- `symbol` (str)*: symbol="01611"; 港股代码可以通过 **ak.stock_hk_spot_em()** 函数返回所有的 pandas.DataFrame 里面的 `代码` 字段获取
- `period` (str)*: period='5'; choice of {'1', '5', '15', '30', '60'}; 其中 1 分钟数据返回近 5 个交易日数据且不复权
- `adjust` (str)*: adjust=''; choice of {'', 'qfq', 'hfq'}; '': 不复权, 'qfq': 前复权, 'hfq': 后复权, 其中 1 分钟数据返回近 5 个交易日数据且不复权
- `start_date` (str)*: start_date="1979-09-01 09:32:00"; 日期时间; 默认返回所有数据
- `end_date` (str)*: end_date="2222-01-01 09:32:00"; 日期时间; 默认返回所有数据

**输出字段**:
- `时间` (object): -
- `开盘` (float64): 注意单位: 港元
- `收盘` (float64): 注意单位: 港元
- `最高` (float64): 注意单位: 港元
- `最低` (float64): 注意单位: 港元
- `成交量` (float64): 注意单位: 股
- `成交额` (float64): 注意单位: 港元
- `最新价` (float64): 注意单位: 港元

**示例代码**:
```python
import akshare as ak

stock_hk_hist_min_em_df = ak.stock_hk_hist_min_em(symbol="01611", period='1', adjust='',
                                                  start_date="2021-09-01 09:32:00",
                                                  end_date="2021-09-07 18:32:00")  # 其中的 start_date 和 end_date 需要设定为近期
print(stock_hk_hist_min_em_df)
```

**标签**: em, 行情, stock, hk, 股票数据, hist, min

---

#### ak.stock_hk_hist

- **描述**: 港股-历史行情数据, 可以选择返回复权后数据, 更新频率为日频
- **数据源**: https://quote.eastmoney.com/hk/08367.html
- **使用限制**: 单次返回指定上市公司的历史行情数据

**输入参数**:
- `symbol` (str)*: symbol="00593"; 港股代码,可以通过 **ak.stock_hk_spot_em()** 函数返回所有港股代码
- `period` (str)*: period='daily'; choice of {'daily', 'weekly', 'monthly'}
- `start_date` (str)*: start_date="19700101"; 开始日期
- `end_date` (str)*: end_date="22220101"; 结束日期
- `adjust` (str)*: adjust="": 返回未复权的数据, 默认; qfq: 返回前复权数据; hfq: 返回后复权数据;

**输出字段**:
- `日期` (object): -
- `开盘` (float64): 注意单位: 港元
- `收盘` (float64): 注意单位: 港元
- `最高` (float64): 注意单位: 港元
- `最低` (float64): 注意单位: 港元
- `成交量` (int64): 注意单位: 股
- `成交额` (float64): 注意单位: 港元
- `振幅` (float64): 注意单位: %
- `涨跌幅` (float64): 注意单位: %
- `涨跌额` (float64): 注意单位: 港元
- `换手率` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_hk_hist_df = ak.stock_hk_hist(symbol="00593", period="daily", start_date="19700101", end_date="22220101", adjust="")
print(stock_hk_hist_df)
```

**标签**: stock, hk, 历史, 股票数据, hist, 行情

---

#### ak.stock_hk_daily

- **描述**: 港股-历史行情数据, 可以选择返回复权后数据,更新频率为日频
- **数据源**: http://stock.finance.sina.com.cn/hkstock/quotes/01336.html(个例)
- **使用限制**: 单次返回指定上市公司的历史行情数据(包括前后复权因子), 提供新浪财经拥有的该股票的所有数据(

**输入参数**:
- `symbol` (str)*: 港股代码,可以通过 **ak.stock_hk_spot()** 函数返回所有港股代码
- `adjust` (str)*: "": 返回未复权的数据 ; qfq: 返回前复权后的数据; hfq: 返回后复权后的数据; qfq-factor: 返回前复权因子和调整; hfq-factor: 返回后复权因子和调整;

**输出字段**:
- `date` (object): 日期
- `open` (float64): 开盘价
- `high` (float64): 最高价
- `low` (float64): 最低价
- `close` (float64): 收盘价
- `volume` (float64): 成交量

**示例代码**:
```python
import akshare as ak

stock_hk_daily_hfq_df = ak.stock_hk_daily(symbol="00700", adjust="hfq")
print(stock_hk_daily_hfq_df)
```

**标签**: stock, hk, 历史, daily, 股票数据, 行情

---

#### ak.stock_hk_famous_spot_em

- **描述**: 东方财富网-行情中心-港股市场-知名港股实时行情数据
- **数据源**: https://quote.eastmoney.com/center/gridlist.html#hk_wellknown
- **使用限制**: 单次返回全部行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): 注意单位: 港元
- `涨跌额` (float64): 注意单位: 港元
- `涨跌幅` (float64): 注意单位: %
- `今开` (float64): 注意单位: 港元
- `最高` (float64): 注意单位: 港元
- `最低` (float64): 注意单位: 港元
- `昨收` (float64): 注意单位: 港元
- `成交量` (float64): 注意单位: 股
- `成交额` (float64): 注意单位: 港元

**示例代码**:
```python
import akshare as ak

stock_hk_famous_spot_em_df = ak.stock_hk_famous_spot_em()
print(stock_hk_famous_spot_em_df)
```

**标签**: 行情, famous, stock, hk, 股票数据, spot, em, 实时

---

#### ak.stock_hk_security_profile_em

- **描述**: 东方财富-港股-证券资料
- **数据源**: https://emweb.securities.eastmoney.com/PC_HKF10/pages/home/index.html?code=03900&type=web&color=w#/CompanyProfile
- **使用限制**: 单次返回全部数据

**输入参数**:
- `symbol` (str)*: symbol="03900"

**输出字段**:
- `证券代码` (object): -
- `证券简称` (object): -
- `上市日期` (object): -
- `证券类型` (object): -
- `发行价` (float64): -
- `发行量(股)` (int64): -
- `每手股数` (int64): -
- `每股面值` (object): -
- `交易所` (object): -
- `板块` (object): -
- `年结日` (object): -
- `ISIN（国际证券识别编码）` (object): -
- `是否沪港通标的` (object): -

**示例代码**:
```python
import akshare as ak

stock_hk_security_profile_em_df = ak.stock_hk_security_profile_em(symbol="03900")
print(stock_hk_security_profile_em_df)
```

**标签**: stock, hk, security, 股票数据, profile, em

---

#### ak.stock_hk_company_profile_em

- **描述**: 东方财富-港股-公司资料
- **数据源**: https://emweb.securities.eastmoney.com/PC_HKF10/pages/home/index.html?code=03900&type=web&color=w#/CompanyProfile
- **使用限制**: 单次返回全部数据

**输入参数**:
- `symbol` (str)*: symbol="03900"

**输出字段**:
- `公司名称` (object): -
- `英文名称` (object): -
- `注册地` (object): -
- `公司成立日期` (object): -
- `所属行业` (object): -
- `董事长` (object): -
- `公司秘书` (object): -
- `员工人数` (int64): -
- `办公地址` (object): -
- `公司网址` (object): -
- `E-MAIL` (object): -
- `年结日` (object): -
- `联系电话` (object): -
- `核数师` (object): -
- `传真` (object): -
- `公司介绍` (object): -

**示例代码**:
```python
import akshare as ak

stock_hk_company_profile_em_df = ak.stock_hk_company_profile_em(symbol="03900")
print(stock_hk_company_profile_em_df)
```

**标签**: stock, company, hk, 股票数据, profile, em

---

#### ak.stock_jgdy_tj_em

- **描述**: 东方财富网-数据中心-特色数据-机构调研-机构调研统计
- **数据源**: http://data.eastmoney.com/jgdy/tj.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `date` (str)*: date="20180928"; 开始查询的时间

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `接待机构数量` (int64): -
- `接待方式` (object): -
- `接待人员` (object): -
- `接待地点` (object): -
- `接待日期` (object): -
- `公告日期` (object): -

**示例代码**:
```python
import akshare as ak

stock_jgdy_tj_em_df = ak.stock_jgdy_tj_em(date="20210128")
print(stock_jgdy_tj_em_df)
```

**标签**: tj, stock, jgdy, 股票数据, em

---

#### ak.stock_jgdy_detail_em

- **描述**: 东方财富网-数据中心-特色数据-机构调研-机构调研详细
- **数据源**: http://data.eastmoney.com/jgdy/xx.html
- **使用限制**: 单次所有历史数据, 由于数据量比较大需要等待一定时间

**输入参数**:
- `date` (str)*: date="20241211"; 开始查询的时间

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `调研机构` (object): -
- `机构类型` (object): -
- `调研人员` (object): -
- `接待方式` (object): -
- `接待人员` (object): -
- `接待地点` (object): -
- `调研日期` (object): -
- `公告日期` (object): -

**示例代码**:
```python
import akshare as ak

stock_jgdy_detail_em_df = ak.stock_jgdy_detail_em(date="20241211")
print(stock_jgdy_detail_em_df)
```

**标签**: detail, stock, jgdy, 股票数据, em

---

#### ak.stock_zyjs_ths

- **描述**: 同花顺-主营介绍
- **数据源**: https://basic.10jqka.com.cn/new/000066/operate.html
- **使用限制**: 单次返回所有数据

**输入参数**:
- `symbol` (str)*: symbol="000066"

**输出字段**:
- `股票代码` (object): -
- `主营业务` (object): -
- `产品类型` (object): -
- `产品名称` (object): -
- `经营范围` (object): -

**示例代码**:
```python
import akshare as ak

stock_zyjs_ths_df = ak.stock_zyjs_ths(symbol="000066")
print(stock_zyjs_ths_df)
```

**标签**: ths, stock, zyjs, 股票数据

---

#### ak.stock_zygc_em

- **描述**: 东方财富网-个股-主营构成
- **数据源**: https://emweb.securities.eastmoney.com/PC_HSF10/BusinessAnalysis/Index?type=web&code=SH688041#
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="SH688041"

**输出字段**:
- `股票代码` (object): -
- `报告日期` (object): -
- `分类类型` (object): -
- `主营构成` (int64): -
- `主营收入` (float64): 注意单位: 元
- `收入比例` (float64): -
- `主营成本` (float64): 注意单位: 元
- `成本比例` (float64): -
- `主营利润` (float64): 注意单位: 元
- `利润比例` (float64): -
- `毛利率` (float64): -

**示例代码**:
```python
import akshare as ak

stock_zygc_em_df = ak.stock_zygc_em(symbol="SH688041")
print(stock_zygc_em_df)
```

**标签**: zygc, stock, em, 股票数据

---

#### ak.stock_gpzy_profile_em

- **描述**: 东方财富网-数据中心-特色数据-股权质押-股权质押市场概况
- **数据源**: https://data.eastmoney.com/gpzy/marketProfile.aspx
- **使用限制**: 单次所有历史数据, 由于数据量比较大需要等待一定时间

**输入参数**:
- `-` (-): -

**输出字段**:
- `交易日期` (object): -
- `A股质押总比例` (float64): 注意单位: %
- `质押公司数量` (float64): -
- `质押笔数` (float64): 注意单位: 笔
- `质押总股数` (float64): 注意单位: 股
- `质押总市值` (float64): 注意单位: 元
- `沪深300指数` (float64): -
- `涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_gpzy_profile_em_df = ak.stock_gpzy_profile_em()
print(stock_gpzy_profile_em_df)
```

**标签**: stock, gpzy, 股票数据, profile, em

---

#### ak.stock_gpzy_pledge_ratio_em

- **描述**: 东方财富网-数据中心-特色数据-股权质押-上市公司质押比例
- **数据源**: https://data.eastmoney.com/gpzy/pledgeRatio.aspx
- **使用限制**: 单次返回指定交易日的所有历史数据; 其中的交易日需要根据网站提供的为准; 请访问 http://data.eastmoney.com/gpzy/pledgeRatio.aspx 查询具体交易日

**输入参数**:
- `date` (str)*: date="20240906"; 请访问 http://data.eastmoney.com/gpzy/pledgeRatio.aspx 查询具体交易日

**输出字段**:
- `序号` (int64): -
- `股票代码` (object): -
- `股票简称` (object): -
- `交易日期` (object): -
- `所属行业` (object): -
- `质押比例` (float64): 注意单位: %
- `质押股数` (float64): 注意单位: 万股
- `质押市值` (float64): 注意单位: 万元
- `质押笔数` (float64): -
- `无限售股质押数` (float64): 注意单位: 万股
- `限售股质押数` (float64): 注意单位: 万股
- `近一年涨跌幅` (float64): 注意单位: %
- `所属行业代码` (object): -

**示例代码**:
```python
import akshare as ak

stock_gpzy_pledge_ratio_em_df = ak.stock_gpzy_pledge_ratio_em(date="20241220")
print(stock_gpzy_pledge_ratio_em_df)
```

**标签**: stock, ratio, gpzy, pledge, 股票数据, em

---

#### ak.stock_gpzy_pledge_ratio_detail_em

- **描述**: 东方财富网-数据中心-特色数据-股权质押-重要股东股权质押明细
- **数据源**: https://data.eastmoney.com/gpzy/pledgeDetail.aspx
- **使用限制**: 单次所有历史数据, 由于数据量比较大需要等待一定时间

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `股票代码` (object): -
- `股票简称` (object): -
- `股东名称` (object): -
- `质押股份数量` (float64): 注意单位: 股
- `占所持股份比例` (float64): 注意单位: %
- `占总股本比例` (float64): 注意单位: %
- `质押机构` (object): -
- `最新价` (float64): 注意单位: 元
- `质押日收盘价` (float64): 注意单位: 元
- `预估平仓线` (float64): 注意单位: 元
- `公告日期` (object): -
- `质押开始日期` (object): -

**示例代码**:
```python
import akshare as ak

stock_gpzy_pledge_ratio_detail_em_df = ak.stock_gpzy_pledge_ratio_detail_em()
print(stock_gpzy_pledge_ratio_detail_em_df)
```

**标签**: em, stock, ratio, gpzy, pledge, 股票数据, detail

---

#### ak.stock_gpzy_distribute_statistics_company_em

- **描述**: 东方财富网-数据中心-特色数据-股权质押-质押机构分布统计-证券公司
- **数据源**: https://data.eastmoney.com/gpzy/distributeStatistics.aspx
- **使用限制**: 单次返回当前时点所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `质押机构` (object): -
- `质押公司数量` (int64): -
- `质押笔数` (int64): -
- `质押数量` (float64): 注意单位: 股
- `未达预警线比例` (float64): 注意单位: %
- `达到预警线未达平仓线比例` (float64): 注意单位: %
- `达到平仓线比例` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_gpzy_distribute_statistics_company_em_df = ak.stock_gpzy_distribute_statistics_company_em()
print(stock_gpzy_distribute_statistics_company_em_df)
```

**标签**: stock, company, gpzy, 股票数据, statistics, distribute, em

---

#### ak.stock_gpzy_distribute_statistics_bank_em

- **描述**: 东方财富网-数据中心-特色数据-股权质押-质押机构分布统计-银行
- **数据源**: https://data.eastmoney.com/gpzy/distributeStatistics.aspx
- **使用限制**: 单次返回当前时点所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `质押机构` (object): -
- `质押公司数量` (int64): -
- `质押笔数` (int64): -
- `质押数量` (float64): 注意单位: 股
- `未达预警线比例` (float64): 注意单位: %
- `达到预警线未达平仓线比例` (float64): 注意单位: %
- `达到平仓线比例` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_em_gpzy_distribute_statistics_bank_df = ak.stock_gpzy_distribute_statistics_bank_em()
print(stock_em_gpzy_distribute_statistics_bank_df)
```

**标签**: stock, bank, gpzy, 股票数据, statistics, distribute, em

---

#### ak.stock_gpzy_industry_data_em

- **描述**: 东方财富网-数据中心-特色数据-股权质押-上市公司质押比例-行业数据
- **数据源**: https://data.eastmoney.com/gpzy/industryData.aspx
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `行业` (object): -
- `平均质押比例` (float64): 注意单位: %
- `公司家数` (float64): -
- `质押总笔数` (float64): -
- `质押总股本` (float64): -
- `最新质押市值` (float64): -
- `统计时间` (object): -

**示例代码**:
```python
import akshare as ak

stock_gpzy_industry_data_em_df = ak.stock_gpzy_industry_data_em()
print(stock_gpzy_industry_data_em_df)
```

**标签**: data, industry, stock, gpzy, 股票数据, em

---

#### ak.stock_sy_profile_em

- **描述**: 东方财富网-数据中心-特色数据-商誉-A股商誉市场概况
- **数据源**: https://data.eastmoney.com/sy/scgk.html
- **使用限制**: 单次所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `报告期` (object): -
- `商誉` (float64): 注意单位: 元
- `商誉减值` (float64): 注意单位: 元
- `净资产` (float64): 注意单位: 元
- `商誉占净资产比例` (float64): -
- `商誉减值占净资产比例` (float64): -
- `净利润规模` (float64): 注意单位: 元
- `商誉减值占净利润比例` (float64): -

**示例代码**:
```python
import akshare as ak

stock_sy_profile_em_df = ak.stock_sy_profile_em()
print(stock_sy_profile_em_df)
```

**标签**: stock, A股, sy, 股票数据, profile, em

---

#### ak.stock_sy_yq_em

- **描述**: 东方财富网-数据中心-特色数据-商誉-商誉减值预期明细
- **数据源**: https://data.eastmoney.com/sy/yqlist.html
- **使用限制**: 单次所有历史数据

**输入参数**:
- `date` (str)*: date="20221231"; 参见网页选项

**输出字段**:
- `序号` (int64): -
- `股票代码` (object): -
- `股票简称` (object): -
- `业绩变动原因` (object): -
- `最新商誉报告期` (object): -
- `最新一期商誉` (float64): 主要单位: 元
- `上年商誉` (float64): 主要单位: 元
- `预计净利润-下限` (int64): 主要单位: 元
- `预计净利润-上限` (int64): 主要单位: 元
- `业绩变动幅度-下限` (float64): 主要单位: %
- `业绩变动幅度-上限` (float64): 主要单位: %
- `上年度同期净利润` (float64): 主要单位: 元
- `公告日期` (object): -
- `交易市场` (object): -

**示例代码**:
```python
import akshare as ak

stock_sy_yq_em_df = ak.stock_sy_yq_em(date="20221231")
print(stock_sy_yq_em_df)
```

**标签**: em, stock, sy, 股票数据, yq

---

#### ak.stock_sy_jz_em

- **描述**: 东方财富网-数据中心-特色数据-商誉-个股商誉减值明细
- **数据源**: https://data.eastmoney.com/sy/jzlist.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `date` (str)*: date="20230331"; 参见网页选项

**输出字段**:
- `序号` (int64): -
- `股票代码` (object): -
- `股票简称` (object): -
- `商誉` (float64): 注意单位: 元
- `商誉减值` (float64): 注意单位: 元
- `商誉减值占净资产比例` (float64): -
- `净利润` (float64): 注意单位: 元
- `商誉减值占净利润比例` (float64): -
- `公告日期` (object): -
- `交易市场` (object): -

**示例代码**:
```python
import akshare as ak

stock_sy_jz_em_df = ak.stock_sy_jz_em(date="20230331")
print(stock_sy_jz_em_df)
```

**标签**: stock, jz, sy, 股票数据, em

---

#### ak.stock_sy_em

- **描述**: 东方财富网-数据中心-特色数据-商誉-个股商誉明细
- **数据源**: https://data.eastmoney.com/sy/list.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `date` (str)*: date="20240630"; 参见网页选项

**输出字段**:
- `序号` (int64): -
- `股票代码` (object): -
- `股票简称` (object): -
- `商誉` (float64): 注意单位: 元
- `商誉占净资产比例` (float64): 
- `净利润` (float64): 注意单位: 元
- `净利润同比` (float64): 
- `上年商誉` (float64): 注意单位: 元
- `公告日期` (object): -
- `交易市场` (object): -

**示例代码**:
```python
import akshare as ak

stock_sy_em_df = ak.stock_sy_em(date="20240630")
print(stock_sy_em_df)
```

**标签**: stock, em, sy, 股票数据

---

#### ak.stock_sy_hy_em

- **描述**: 东方财富网-数据中心-特色数据-商誉-行业商誉
- **数据源**: https://data.eastmoney.com/sy/hylist.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `date` (str)*: date="20240930"; 参见网页选项

**输出字段**:
- `行业名称` (object): -
- `公司家数` (int64): -
- `商誉规模` (float64): -
- `净资产` (float64): -
- `商誉规模占净资产规模比例` (float64): -
- `净利润规模` (float64): -

**示例代码**:
```python
import akshare as ak

stock_sy_hy_em_df = ak.stock_sy_hy_em(date="20240930")
print(stock_sy_hy_em_df)
```

**标签**: stock, sy, 股票数据, hy, em

---

#### ak.stock_account_statistics_em

- **描述**: 东方财富网-数据中心-特色数据-股票账户统计
- **数据源**: https://data.eastmoney.com/cjsj/gpkhsj.html
- **使用限制**: 单次返回从 201504 开始 202308 的所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `数据日期` (object): -
- `新增投资者-数量` (float64): 注意单位: 万户
- `新增投资者-环比` (float64): -
- `新增投资者-同比` (float64): -
- `期末投资者-总量` (float64): 注意单位: 万户
- `期末投资者-A股账户` (float64): 注意单位: 万户
- `期末投资者-B股账户` (float64): 注意单位: 万户
- `沪深总市值` (float64): -
- `沪深户均市值` (float64): 注意单位: 万
- `上证指数-收盘` (float64): -
- `上证指数-涨跌幅` (float64): -

**示例代码**:
```python
import akshare as ak

stock_account_statistics_em_df = ak.stock_account_statistics_em()
print(stock_account_statistics_em_df)
```

**标签**: 股票, stock, account, 股票数据, statistics, em

---

#### ak.stock_analyst_rank_em

- **描述**: 东方财富网-数据中心-研究报告-东方财富分析师指数
- **数据源**: https://data.eastmoney.com/invest/invest/list.html
- **使用限制**: 单次获取指定年份的所有数据

**输入参数**:
- `year` (str)*: year='2024'; 从 2013 年至今

**输出字段**:
- `序号` (int64): -
- `分析师名称` (object): -
- `分析师单位` (object): -
- `年度指数` (float64): -
- `xxxx年收益率` (float64): 其中 xxxx 表示指定的年份; 注意单位: %
- `3个月收益率` (float64): 注意单位: %
- `6个月收益率` (float64): 注意单位: %
- `12个月收益率` (float64): 注意单位: %
- `成分股个数` (int64): -
- `xxxx最新个股评级-股票名称` (object): 其中 xxxx 表示指定的年份
- `xxxx最新个股评级-股票代码` (object): 其中 xxxx 表示指定的年份
- `分析师ID` (object): -
- `行业代码` (object): -
- `行业` (object): -
- `更新日期` (object): 数据更新日期
- `年度` (object): 数据更新年度

**示例代码**:
```python
import akshare as ak

stock_analyst_rank_em_df = ak.stock_analyst_rank_em(year='2024')
print(stock_analyst_rank_em_df)
```

**标签**: stock, rank, 指数, analyst, 股票数据, em

---

#### ak.stock_analyst_detail_em

- **描述**: 东方财富网-数据中心-研究报告-东方财富分析师指数-分析师详情
- **数据源**: https://data.eastmoney.com/invest/invest/11000257131.html
- **使用限制**: 单次获取指定 indicator 指定的数据

**输入参数**:
- `analyst_id` (str)*: analyst_id="11000257131"; 分析师ID, 从 ak.stock_analyst_rank_em() 获取
- `indicator` (str)*: indicator="最新跟踪成分股"; 从 {"最新跟踪成分股", "历史跟踪成分股", "历史指数"} 中选择

**输出字段**:
- `序号` (int64): -
- `股票代码` (object): -
- `股票名称` (object): -
- `调入日期` (object): -
- `最新评级日期` (object): -
- `当前评级名称` (object): -
- `成交价格(前复权)` (float64): -
- `最新价格` (float64): -
- `阶段涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_analyst_detail_em_df = ak.stock_analyst_detail_em(analyst_id="11000200926", indicator="最新跟踪成分股")
print(stock_analyst_detail_em_df)
```

**标签**: detail, stock, 指数, analyst, 股票数据, em

---

#### ak.stock_comment_em

- **描述**: 东方财富网-数据中心-特色数据-千股千评
- **数据源**: https://data.eastmoney.com/stockcomment/
- **使用限制**: 单次获取所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌幅` (float64): -
- `换手率` (float64): 注意单位: %
- `市盈率` (float64): -
- `主力成本` (float64): -
- `机构参与度` (float64): -
- `综合得分` (float64): -
- `上升` (int64): 注意: 正负号
- `目前排名` (int64): -
- `关注指数` (float64): -
- `交易日` (float64): -

**示例代码**:
```python
import akshare as ak

stock_comment_em_df = ak.stock_comment_em()
print(stock_comment_em_df)
```

**标签**: stock, em, 股票数据, comment

---

#### ak.stock_comment_detail_zlkp_jgcyd_em

- **描述**: 东方财富网-数据中心-特色数据-千股千评-主力控盘-机构参与度
- **数据源**: https://data.eastmoney.com/stockcomment/stock/600000.html
- **使用限制**: 单次获取所有 symbol 的数据

**输入参数**:
- `symbol` (str)*: symbol="600000"

**输出字段**:
- `交易日` (object): -
- `机构参与度` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_comment_detail_zlkp_jgcyd_em_df = ak.stock_comment_detail_zlkp_jgcyd_em(symbol="600000")
print(stock_comment_detail_zlkp_jgcyd_em_df)
```

**标签**: em, jgcyd, stock, comment, 股票数据, detail, zlkp

---

#### ak.stock_comment_detail_zhpj_lspf_em

- **描述**: 东方财富网-数据中心-特色数据-千股千评-综合评价-历史评分
- **数据源**: https://data.eastmoney.com/stockcomment/stock/600000.html
- **使用限制**: 单次获取指定 symbol 的数据

**输入参数**:
- `symbol` (str)*: symbol="600000"

**输出字段**:
- `日期` (object): -
- `评分` (float64): -

**示例代码**:
```python
import akshare as ak

stock_comment_detail_zhpj_lspf_em_df = ak.stock_comment_detail_zhpj_lspf_em(symbol="600000")
print(stock_comment_detail_zhpj_lspf_em_df)
```

**标签**: em, stock, comment, lspf, 历史, 股票数据, zhpj, detail

---

#### ak.stock_comment_detail_scrd_focus_em

- **描述**: 东方财富网-数据中心-特色数据-千股千评-市场热度-用户关注指数
- **数据源**: https://data.eastmoney.com/stockcomment/stock/600000.html
- **使用限制**: 单次获取所有数据

**输入参数**:
- `symbol` (str)*: symbol="600000"

**输出字段**:
- `交易日` (object): -
- `用户关注指数` (float64): -

**示例代码**:
```python
import akshare as ak

stock_comment_detail_scrd_focus_em_df = ak.stock_comment_detail_scrd_focus_em(symbol="600000")
print(stock_comment_detail_scrd_focus_em_df)
```

**标签**: em, stock, comment, 指数, focus, scrd, 股票数据, detail

---

#### ak.stock_comment_detail_scrd_desire_em

- **描述**: 东方财富网-数据中心-特色数据-千股千评-市场热度-市场参与意愿
- **数据源**: https://data.eastmoney.com/stockcomment/stock/600000.html
- **使用限制**: 单次获取所有数据

**输入参数**:
- `symbol` (str)*: symbol="600000"

**输出字段**:
- `日期时间` (datetime64): -
- `大户` (float64): -
- `全部` (float64): -
- `散户` (float64): -

**示例代码**:
```python
import akshare as ak

stock_comment_detail_scrd_desire_em_df = ak.stock_comment_detail_scrd_desire_em(symbol="600000")
print(stock_comment_detail_scrd_desire_em_df)
```

**标签**: em, stock, comment, desire, scrd, 股票数据, detail

---

#### ak.stock_comment_detail_scrd_desire_daily_em

- **描述**: 东方财富网-数据中心-特色数据-千股千评-市场热度-日度市场参与意愿
- **数据源**: https://data.eastmoney.com/stockcomment/stock/600000.html
- **使用限制**: 单次获取指定 symbol 的数据

**输入参数**:
- `symbol` (str)*: symbol="600000"

**输出字段**:
- `交易日` (object): -
- `当日意愿上升` (float64): -
- `5日平均参与意愿变化` (float64): -

**示例代码**:
```python
import akshare as ak

stock_comment_detail_scrd_desire_daily_em_df = ak.stock_comment_detail_scrd_desire_daily_em(symbol="600000")
print(stock_comment_detail_scrd_desire_daily_em_df)
```

**标签**: em, stock, comment, desire, scrd, 股票数据, daily, detail

---

#### ak.stock_hsgt_fund_flow_summary_em

- **描述**: 东方财富网-数据中心-资金流向-沪深港通资金流向
- **数据源**: https://data.eastmoney.com/hsgt/index.html#lssj
- **使用限制**: 单次获取沪深港通资金流向数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `交易日` (object): -
- `类型` (object): -
- `板块` (object): -
- `资金方向` (object): -
- `交易状态` (int64): 3 为收盘
- `成交净买额` (float64): 注意单位: 亿元
- `资金净流入` (float64): 注意单位: 亿元
- `当日资金余额` (float64): 注意单位: 亿元
- `上涨数` (int64): -
- `持平数` (int64): -
- `下跌数` (int64): -
- `相关指数` (object): -
- `指数涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_hsgt_fund_flow_summary_em_df = ak.stock_hsgt_fund_flow_summary_em()
print(stock_hsgt_fund_flow_summary_em_df)
```

**标签**: summary, stock, hsgt, 股票数据, fund, em, flow

---

#### ak.stock_sgt_settlement_exchange_rate_szse

- **描述**: 深港通-港股通业务信息-结算汇率
- **数据源**: https://www.szse.cn/szhk/hkbussiness/exchangerate/index.html
- **使用限制**: 单次获取所有深港通结算汇率数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `适用日期` (object): -
- `买入结算汇兑比率` (float64): -
- `卖出结算汇兑比率` (float64): -
- `货币种类` (object): -

**示例代码**:
```python
import akshare as ak

stock_sgt_settlement_exchange_rate_szse_df = ak.stock_sgt_settlement_exchange_rate_szse()
print(stock_sgt_settlement_exchange_rate_szse_df)
```

**标签**: stock, exchange, settlement, szse, 股票数据, sgt, rate

---

#### ak.stock_sgt_settlement_exchange_rate_sse

- **描述**: 沪港通-港股通信息披露-结算汇兑
- **数据源**: http://www.sse.com.cn/services/hkexsc/disclo/ratios
- **使用限制**: 单次获取所有沪港通结算汇率数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `适用日期` (object): -
- `买入结算汇兑比率` (float64): -
- `卖出结算汇兑比率` (float64): -
- `货币种类` (object): -

**示例代码**:
```python
import akshare as ak

stock_sgt_settlement_exchange_rate_sse_df = ak.stock_sgt_settlement_exchange_rate_sse()
print(stock_sgt_settlement_exchange_rate_sse_df)
```

**标签**: sse, stock, exchange, settlement, 股票数据, sgt, rate

---

#### ak.stock_sgt_reference_exchange_rate_szse

- **描述**: 深港通-港股通业务信息-参考汇率
- **数据源**: https://www.szse.cn/szhk/hkbussiness/exchangerate/index.html
- **使用限制**: 单次获取所有深港通参考汇率数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `适用日期` (object): -
- `参考汇率买入价` (float64): -
- `参考汇率卖出价` (float64): -
- `货币种类` (object): -

**示例代码**:
```python
import akshare as ak

stock_sgt_reference_exchange_rate_szse_df = ak.stock_sgt_reference_exchange_rate_szse()
print(stock_sgt_reference_exchange_rate_szse_df)
```

**标签**: stock, exchange, reference, szse, 股票数据, sgt, rate

---

#### ak.stock_sgt_reference_exchange_rate_sse

- **描述**: 沪港通-港股通信息披露-参考汇率
- **数据源**: http://www.sse.com.cn/services/hkexsc/disclo/ratios/
- **使用限制**: 单次获取所有沪港通参考汇率数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `适用日期` (object): -
- `参考汇率买入价` (float64): -
- `参考汇率卖出价` (float64): -
- `货币种类` (object): -

**示例代码**:
```python
import akshare as ak

stock_sgt_reference_exchange_rate_sse_df = ak.stock_sgt_reference_exchange_rate_sse()
print(stock_sgt_reference_exchange_rate_sse_df)
```

**标签**: sse, stock, exchange, reference, 股票数据, sgt, rate

---

#### ak.stock_hk_ggt_components_em

- **描述**: 东方财富网-行情中心-港股市场-港股通成份股
- **数据源**: https://quote.eastmoney.com/center/gridlist.html#hk_components
- **使用限制**: 单次获取所有港股通成份股数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): 注意单位: HKD
- `涨跌额` (float64): -
- `涨跌幅` (float64): -
- `今开` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `昨收` (float64): -
- `成交量` (float64): 注意单位: 股
- `成交额` (float64): 注意单位: 港元

**示例代码**:
```python
import akshare as ak

stock_hk_ggt_components_em_df = ak.stock_hk_ggt_components_em()
print(stock_hk_ggt_components_em_df)
```

**标签**: 行情, stock, ggt, hk, 股票数据, components, em

---

#### ak.stock_hsgt_fund_min_em

- **描述**: 东方财富-数据中心-沪深港通-市场概括-分时数据
- **数据源**: https://data.eastmoney.com/hsgt/hsgtDetail/scgk.html
- **使用限制**: 单次返回指定 symbol 的所有数据

**输入参数**:
- `symbol` (str)*: symbol="北向资金"; choice of {"北向资金", "南向资金"}

**输出字段**:
- `日期` (object): 日期
- `时间` (object): 时间
- `沪股通` (float64): 注意单位: 万元
- `深股通` (float64): 注意单位: 万元
- `北向资金` (float64): 注意单位: 万元

**示例代码**:
```python
import akshare as ak

stock_hsgt_fund_min_em_df = ak.stock_hsgt_fund_min_em(symbol="北向资金")
print(stock_hsgt_fund_min_em_df)
```

**标签**: em, stock, hsgt, 股票数据, fund, min

---

#### ak.stock_hsgt_board_rank_em

- **描述**: 东方财富网-数据中心-沪深港通持股-板块排行
- **数据源**: https://data.eastmoney.com/hsgtcg/bk.html
- **使用限制**: 单次获取指定 symbol 和 indicator 的所有数据

**输入参数**:
- `symbol` (str)*: symbol="北向资金增持行业板块排行"; choice of {"北向资金增持行业板块排行", "北向资金增持概念板块排行", "北向资金增持地域板块排行"}
- `indicator` (str)*: indicator="今日"; choice of {"今日", "3日", "5日", "10日", "1月", "1季", "1年"}

**输出字段**:
- `序号` (int64): -
- `名称` (object): -
- `最新涨跌幅` (float64): 注意单位: %
- `北向资金今日持股-股票只数` (float64): -
- `北向资金今日持股-市值` (float64): 注意单位: 元
- `北向资金今日持股-占板块比` (float64): -
- `北向资金今日持股-占北向资金比` (float64): -
- `北向资金今日增持估计-股票只数` (float64): -
- `北向资金今日增持估计-市值` (float64): 注意单位: 元
- `北向资金今日增持估计-市值增幅` (float64): -
- `北向资金今日增持估计-占板块比` (float64): -
- `北向资金今日增持估计-占北向资金比` (float64): -
- `今日增持最大股-市值` (float64): -
- `今日增持最大股-占股本比` (float64): -
- `今日减持最大股-占股本比` (float64): -
- `今日减持最大股-市值` (float64): -
- `报告时间` (object): -

**示例代码**:
```python
import akshare as ak

stock_hsgt_board_rank_em_df = ak.stock_hsgt_board_rank_em(symbol="北向资金增持行业板块排行", indicator="今日")
print(stock_hsgt_board_rank_em_df)
```

**标签**: stock, rank, board, hsgt, 股票数据, em

---

#### ak.stock_hsgt_hold_stock_em

- **描述**: 东方财富网-数据中心-沪深港通持股-个股排行
- **数据源**: https://data.eastmoney.com/hsgtcg/list.html
- **使用限制**: 单次获取指定 market 和 indicator 的所有数据

**输入参数**:
- `market` (str)*: market="沪股通"; choice of {"北向", "沪股通", "深股通"}
- `indicator` (str)*: indicator="沪股通"; choice of {"今日排行", "3日排行", "5日排行", "10日排行", "月排行", "季排行", "年排行"}

**输出字段**:
- `序号` (int32): -
- `代码` (object): -
- `名称` (object): -
- `今日收盘价` (float64): -
- `今日涨跌幅` (float64): 注意单位: %
- `今日持股-股数` (float64): 注意单位: 万
- `今日持股-市值` (float64): 注意单位: 万
- `今日持股-占流通股比` (float64): 注意单位: %
- `今日持股-占总股本比` (float64): 注意单位: %
- `增持估计-股数` (float64): 注意单位: 万; 主要字段名根据 indicator 变化
- `增持估计-市值` (float64): 注意单位: 万; 主要字段名根据 indicator 变化
- `增持估计-市值增幅` (object): 注意单位: %; 主要字段名根据 indicator 变化
- `增持估计-占流通股比` (float64): 注意单位: ‰; 主要字段名根据 indicator 变化
- `增持估计-占总股本比` (float64): 注意单位: ‰; 主要字段名根据 indicator 变化
- `所属板块` (object): -
- `日期` (object): -

**示例代码**:
```python
import akshare as ak

stock_em_hsgt_hold_stock_df = ak.stock_hsgt_hold_stock_em(market="北向", indicator="今日排行")
print(stock_em_hsgt_hold_stock_df)
```

**标签**: stock, hold, hsgt, 股票数据, em

---

#### ak.stock_hsgt_stock_statistics_em

- **描述**: 东方财富网-数据中心-沪深港通-沪深港通持股-每日个股统计
- **数据源**: http://data.eastmoney.com/hsgtcg/StockStatistics.aspx
- **使用限制**: 单次获取指定 market 的 start_date 和 end_date 之间的所有数据, 该接口只能获取近期的数据

**输入参数**:
- `symbol` (str)*: symbol="北向持股"; choice of {"北向持股", "沪股通持股", "深股通持股", "南向持股"}
- `start_date` (str)*: start_date="20210601"; 此处指定近期交易日
- `end_date` (str)*: end_date="20210608"; 此处指定近期交易日

**输出字段**:
- `持股日期` (object): -
- `股票代码` (object): -
- `股票简称` (object): -
- `当日收盘价` (float64): 注意单位: 元; 南向持股单位为: 港元
- `当日涨跌幅` (float64): 注意单位: %
- `持股数量` (float64): 注意单位: 万股
- `持股市值` (float64): 注意单位: 万元
- `持股数量占发行股百分比` (float64): 注意单位: %
- `持股市值变化-1日` (float64): 注意单位: 元
- `持股市值变化-5日` (float64): 注意单位: 元
- `持股市值变化-10日` (float64): 注意单位: 元

**示例代码**:
```python
import akshare as ak

stock_hsgt_stock_statistics_em_df = ak.stock_hsgt_stock_statistics_em(symbol="北向持股", start_date="20211027", end_date="20211027")
print(stock_hsgt_stock_statistics_em_df)
```

**标签**: stock, hsgt, 股票数据, statistics, em

---

#### ak.stock_hsgt_institution_statistics_em

- **描述**: 东方财富网-数据中心-沪深港通-沪深港通持股-机构排行
- **数据源**: http://data.eastmoney.com/hsgtcg/InstitutionStatistics.aspx
- **使用限制**: 单次获取指定 market 的所有数据, 该接口只能获取近期的数据

**输入参数**:
- `market` (str)*: market="北向持股"; choice of {"北向持股", "沪股通持股", "深股通持股", "南向持股"}
- `start_date` (str)*: start_date="20201218"; 此处指定近期交易日
- `end_date` (str)*: end_date="20201218"; 此处指定近期交易日

**输出字段**:
- `持股日期` (object): -
- `机构名称` (object): -
- `持股只数` (float64): 注意单位: 只
- `持股市值` (float64): 注意单位: 元; 南向持股单位为: 港元
- `持股市值变化-1日` (float64): 注意单位: 元; 南向持股单位为: 港元
- `持股市值变化-5日` (float64): 注意单位: 元; 南向持股单位为: 港元
- `持股市值变化-10日` (float64): 注意单位: 元; 南向持股单位为: 港元

**示例代码**:
```python
import akshare as ak

stock_hsgt_institution_statistics_em_df = ak.stock_hsgt_institution_statistics_em(market="北向持股", start_date="20201218", end_date="20201218")
print(stock_hsgt_institution_statistics_em_df)
```

**标签**: stock, hsgt, 股票数据, institution, statistics, em

---

#### ak.stock_hsgt_sh_hk_spot_em

- **描述**: 东方财富网-行情中心-沪深港通-港股通(沪>港)-股票；按股票代码排序
- **数据源**: https://quote.eastmoney.com/center/gridlist.html#hk_sh_stocks
- **使用限制**: 单次获取所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): 注意单位: HKD
- `涨跌额` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `今开` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `昨收` (float64): -
- `成交量` (float64): 注意单位: 亿股
- `成交额` (float64): 注意单位: 亿港元

**示例代码**:
```python
import akshare as ak

stock_hsgt_sh_hk_spot_em_df = ak.stock_hsgt_sh_hk_spot_em()
print(stock_hsgt_sh_hk_spot_em_df)
```

**标签**: 股票, 行情, stock, spot, hk, hsgt, 股票数据, sh, em

---

#### ak.stock_hsgt_hist_em

- **描述**: 东方财富网-数据中心-资金流向-沪深港通资金流向-沪深港通历史数据
- **数据源**: https://data.eastmoney.com/hsgt/index.html
- **使用限制**: 单次获取指定 symbol 的所有数据

**输入参数**:
- `symbol` (str)*: symbol="北向资金"; choice of {"北向资金", "沪股通", "深股通", "南向资金", "港股通沪", "港股通深"}

**输出字段**:
- `日期` (object): -
- `当日成交净买额` (float64): 注意单位: 亿元
- `买入成交额` (float64): 注意单位: 亿元
- `卖出成交额` (float64): 注意单位: 亿元
- `历史累计净买额` (float64): 注意单位: 万亿元
- `当日资金流入` (float64): 注意单位: 亿元
- `当日余额` (float64): 注意单位: 亿元
- `持股市值` (float64): 注意单位: 元
- `领涨股` (object): -
- `领涨股-涨跌幅` (float64): 注意单位: %
- `沪深300` (float64): -
- `沪深300-涨跌幅` (float64): 注意单位: %
- `领涨股-代码` (object): -

**示例代码**:
```python
import akshare as ak

stock_hsgt_hist_em_df = ak.stock_hsgt_hist_em(symbol="北向资金")
print(stock_hsgt_hist_em_df)
```

**标签**: stock, hsgt, 历史, 股票数据, hist, em

---

#### ak.stock_hsgt_individual_em

- **描述**: 东方财富网-数据中心-沪深港通-沪深港通持股-具体股票
- **数据源**: https://data.eastmoney.com/hsgt/StockHdDetail/002008.html
- **使用限制**: 单次获取指定 symbol 的截至 20240816 的数据

**输入参数**:
- `symbol` (str)*: symbol="002008"; 支持港股和A股

**输出字段**:
- `持股日期` (object): -
- `当日收盘价` (float64): 注意单位: 元
- `当日涨跌幅` (float64): 注意单位: %
- `持股数量` (int64): 注意单位: 股
- `持股市值` (float64): 注意单位: 元
- `持股数量占A股百分比` (float64): 注意单位: %
- `今日增持股数` (float64): 注意单位: 股
- `今日增持资金` (float64): 注意单位: 元
- `今日持股市值变化` (float64): 注意单位: 元

**示例代码**:
```python
import akshare as ak

stock_hsgt_individual_em_df = ak.stock_hsgt_individual_em(symbol="002008")
print(stock_hsgt_individual_em_df)
```

**标签**: 股票, stock, hsgt, 股票数据, individual, em

---

#### ak.stock_hsgt_individual_detail_em

- **描述**: 东方财富网-数据中心-沪深港通-沪深港通持股-具体股票-个股详情
- **数据源**: http://data.eastmoney.com/hsgtcg/StockHdStatistics/002008.html(示例)
- **使用限制**: 单次获取指定 symbol 的在 start_date 和 end_date 之间的所有数据; 注意只能返回 90 个交易日内的数据

**输入参数**:
- `symbol` (str)*: symbol="002008"
- `start_date` (str)*: start_date="20210830"; 注意只能返回离最近交易日 90 个交易日内的数据
- `end_date` (str)*: end_date="20211026"; 注意只能返回离最近交易日 90 个交易日内的数据

**输出字段**:
- `持股日期` (object): -
- `当日收盘价` (float64): 注意单位: 元
- `当日涨跌幅` (float64): 注意单位: %
- `机构名称` (object): -
- `持股数量` (int64): 注意单位: 股
- `持股市值` (float64): 注意单位: 元
- `持股数量占A股百分比` (float64): 注意单位: %
- `持股市值变化-1日` (float64): 注意单位: 元
- `持股市值变化-5日` (float64): 注意单位: 元
- `持股市值变化-10日` (float64): 注意单位: 元

**示例代码**:
```python
import akshare as ak

stock_hsgt_individual_detail_em_df = ak.stock_hsgt_individual_detail_em(
	symbol="002008",
	start_date="20210830",
	end_date="20211026"
)
print(stock_hsgt_individual_detail_em_df)
```

**标签**: 股票, em, stock, hsgt, 股票数据, individual, detail

---

#### ak.stock_tfp_em

- **描述**: 东方财富网-数据中心-特色数据-停复牌信息
- **数据源**: https://data.eastmoney.com/tfpxx/
- **使用限制**: 单次获取指定 date 的停复牌数据, 具体更新逻辑跟目标网页统一

**输入参数**:
- `date` (str)*: date="20240426"

**输出字段**:
- `序号` (int64): 
- `代码` (object): 
- `名称` (object): 
- `停牌时间` (object): 
- `停牌截止时间` (object): 
- `停牌期限` (object): 
- `停牌原因` (object): 
- `所属市场` (object): 
- `预计复牌时间` (object): 

**示例代码**:
```python
import akshare as ak

stock_tfp_em_df = ak.stock_tfp_em(date="20240426")
print(stock_tfp_em_df)
```

**标签**: stock, em, tfp, 股票数据

---

#### ak.news_trade_notify_suspend_baidu

- **描述**: 百度股市通-交易提醒-停复牌
- **数据源**: https://gushitong.baidu.com/calendar
- **使用限制**: 单次获取指定 date 的停复牌数据, 提供港股的停复牌数据

**输入参数**:
- `date` (str)*: date="20241107"

**输出字段**:
- `股票代码` (object): 
- `股票简称` (object): 
- `交易所` (object): 
- `停牌时间` (object): 
- `复牌时间` (object): 
- `停牌事项说明` (object): 

**示例代码**:
```python
import akshare as ak

news_trade_notify_suspend_baidu_df = ak.news_trade_notify_suspend_baidu(date="20241107")
print(news_trade_notify_suspend_baidu_df)
```

**标签**: baidu, notify, 股票数据, trade, news, suspend

---

#### ak.news_trade_notify_dividend_baidu

- **描述**: 百度股市通-交易提醒-分红派息
- **数据源**: https://gushitong.baidu.com/calendar
- **使用限制**: 单次获取指定 date 的分红派息数据, 提供港股的分红派息数据

**输入参数**:
- `date` (str)*: date="20241107"

**输出字段**:
- `股票代码` (object): 
- `除权日` (object): 
- `分红` (object): 
- `送股` (object): 
- `转增` (object): 
- `实物` (object): 
- `交易所` (object): 
- `股票简称` (object): 
- `报告期` (object): 

**示例代码**:
```python
import akshare as ak

news_trade_notify_dividend_baidu_df = ak.news_trade_notify_dividend_baidu(date="20241107")
print(news_trade_notify_dividend_baidu_df)
```

**标签**: baidu, dividend, notify, 股票数据, trade, news

---

#### ak.stock_news_em

- **描述**: 东方财富指定个股的新闻资讯数据
- **数据源**: https://so.eastmoney.com/news/s?keyword=603777
- **使用限制**: 指定 symbol 当日最近 100 条新闻资讯数据

**输入参数**:
- `symbol` (str)*: symbol="603777"; 股票代码或其他关键词

**输出字段**:
- `关键词` (object): -
- `新闻标题` (object): -
- `新闻内容` (object): -
- `发布时间` (object): -
- `文章来源` (object): -
- `新闻链接` (object): -

**示例代码**:
```python
import akshare as ak

stock_news_em_df = ak.stock_news_em(symbol="603777")
print(stock_news_em_df)
```

**标签**: stock, news, em, 股票数据

---

#### ak.stock_news_main_cx

- **描述**: 财新网-财新数据通-内容精选
- **数据源**: https://cxdata.caixin.com/pc/
- **使用限制**: 返回所有历史新闻数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `tag` (object): -
- `summary` (object): -
- `interval_time` (object): -
- `pub_time` (object): -
- `url` (object): -

**示例代码**:
```python
import akshare as ak

stock_news_main_cx_df = ak.stock_news_main_cx()
print(stock_news_main_cx_df)
```

**标签**: stock, cx, main, 股票数据, news

---

#### ak.news_report_time_baidu

- **描述**: 百度股市通-财报发行
- **数据源**: https://gushitong.baidu.com/calendar
- **使用限制**: 单次获取指定 date 的财报发行, 提供港股的财报发行数据

**输入参数**:
- `date` (str)*: date="20241107"

**输出字段**:
- `股票代码` (object): 
- `交易所` (object): 
- `股票简称` (object): 
- `财报期` (object): 

**示例代码**:
```python
import akshare as ak

news_report_time_baidu_df = ak.news_report_time_baidu(date="20241107")
print(news_report_time_baidu_df)
```

**标签**: report, time, baidu, 股票数据, news

---

#### ak.stock_dxsyl_em

- **描述**: 东方财富网-数据中心-新股申购-打新收益率
- **数据源**: https://data.eastmoney.com/xg/xg/dxsyl.html
- **使用限制**: 单次获取所有打新收益率数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `股票代码` (object): -
- `股票简称` (object): -
- `发行价` (float64): -
- `最新价` (float64): -
- `网上发行中签率` (float64): 注意单位: %
- `网上有效申购股数` (int64): -
- `网上有效申购户数` (int64): 注意单位: 户
- `网上超额认购倍数` (float64): -
- `网下配售中签率` (float64): 注意单位: %
- `网下有效申购股数` (int64): -
- `网下有效申购户数` (int64): 注意单位: 户
- `网下配售认购倍数` (float64): -
- `总发行数量` (int64): -
- `开盘溢价` (float64): -
- `首日涨幅` (float64): -
- `上市日期` (object): -

**示例代码**:
```python
import akshare as ak

stock_dxsyl_em_df = ak.stock_dxsyl_em()
print(stock_dxsyl_em_df)
```

**标签**: dxsyl, stock, em, 股票数据

---

#### ak.stock_xgsglb_em

- **描述**: 东方财富网-数据中心-新股数据-新股申购-新股申购与中签查询
- **数据源**: https://data.eastmoney.com/xg/xg/default_2.html
- **使用限制**: 单次获取指定 market 的新股申购与中签查询数据

**输入参数**:
- `symbol` (str)*: symbol="全部股票"; choice of {"全部股票", "沪市主板", "科创板", "深市主板", "创业板", "北交所"}

**输出字段**:
- `股票代码` (object): -
- `股票简称` (object): -
- `交易所` (object): -
- `申购代码` (object): -
- `发行总数` (float64): 注意单位: 股
- `网上发行` (int64): 注意单位: 股
- `顶格申购需配市值` (float64): 注意单位: 股
- `申购上限` (int64): -
- `发行价格` (float64): -
- `最新价` (float64): -
- `首日收盘价` (float64): -
- `申购日期` (object): -
- `中签号公布日` (object): -
- `中签缴款日期` (object): -
- `上市日期` (object): -
- `发行市盈率` (float64): -
- `行业市盈率` (float64): -
- `中签率` (float64): 注意单位: %
- `询价累计报价倍数` (float64): -
- `配售对象报价家数` (float64): -
- `连续一字板数量` (object): -
- `涨幅` (float64): 注意单位: %
- `每中一签获利` (float64): 注意单位: 元

**示例代码**:
```python
import akshare as ak

stock_xgsglb_em_df = ak.stock_xgsglb_em(symbol="全部股票")
print(stock_xgsglb_em_df)
```

**标签**: xgsglb, stock, em, 股票数据

---

#### ak.stock_yjbb_em

- **描述**: 东方财富-数据中心-年报季报-业绩报表
- **数据源**: http://data.eastmoney.com/bbsj/202003/yjbb.html
- **使用限制**: 单次获取指定 date 的业绩报告数据

**输入参数**:
- `date` (str)*: date="20200331"; choice of {"XXXX0331", "XXXX0630", "XXXX0930", "XXXX1231"}; 从 20100331 开始

**输出字段**:
- `序号` (int64): -
- `股票代码` (object): -
- `股票简称` (object): -
- `每股收益` (float64): 注意单位: 元
- `营业总收入-营业总收入` (float64): 注意单位: 元
- `营业总收入-同比增长` (float64): 注意单位: %
- `营业总收入-季度环比增长` (float64): 注意单位: %
- `净利润-净利润` (float64): 注意单位: 元
- `净利润-同比增长` (float64): 注意单位: %
- `净利润-季度环比增长` (float64): 注意单位: %
- `每股净资产` (float64): 注意单位: 元
- `净资产收益率` (float64): 注意单位: %
- `每股经营现金流量` (float64): 注意单位: 元
- `销售毛利率` (float64): 注意单位: %
- `所处行业` (object): -
- `最新公告日期` (object): -

**示例代码**:
```python
import akshare as ak

stock_yjbb_em_df = ak.stock_yjbb_em(date="20220331")
print(stock_yjbb_em_df)
```

**标签**: stock, em, yjbb, 股票数据

---

#### ak.stock_yjkb_em

- **描述**: 东方财富-数据中心-年报季报-业绩快报
- **数据源**: https://data.eastmoney.com/bbsj/202003/yjkb.html
- **使用限制**: 单次获取指定 date 的业绩快报数据

**输入参数**:
- `date` (str)*: date="20200331"; choice of {"XXXX0331", "XXXX0630", "XXXX0930", "XXXX1231"}; 从 20100331 开始

**输出字段**:
- `序号` (object): -
- `股票代码` (object): -
- `股票简称` (object): -
- `每股收益` (object): -
- `营业收入-营业收入` (object): -
- `营业收入-去年同期` (object): -
- `营业收入-同比增长` (str): -
- `营业收入-季度环比增长` (object): -
- `净利润-净利润` (object): -
- `净利润-去年同期` (object): -
- `净利润-同比增长` (str): -
- `净利润-季度环比增长` (object): -
- `每股净资产` (object): -
- `净资产收益率` (object): -
- `所处行业` (object): -
- `公告日期` (object): -
- `市场板块` (object): -
- `证券类型` (object): -

**示例代码**:
```python
import akshare as ak

stock_yjkb_em_df = ak.stock_yjkb_em(date="20200331")
print(stock_yjkb_em_df)
```

**标签**: yjkb, stock, em, 股票数据

---

#### ak.stock_yjyg_em

- **描述**: 东方财富-数据中心-年报季报-业绩预告
- **数据源**: https://data.eastmoney.com/bbsj/202003/yjyg.html
- **使用限制**: 单次获取指定 date 的业绩预告数据

**输入参数**:
- `date` (str)*: date="20200331"; choice of {"XXXX0331", "XXXX0630", "XXXX0930", "XXXX1231"}; 从 20081231 开始

**输出字段**:
- `序号` (object): -
- `股票代码` (object): -
- `股票简称` (object): -
- `预测指标` (float64): -
- `业绩变动` (float64): -
- `预测数值` (float64): 注意单位: 元
- `业绩变动幅度` (float64): 注意单位: %
- `业绩变动原因` (float64): -
- `预告类型` (float64): -
- `上年同期值` (float64): 注意单位: 元
- `公告日期` (float64): -

**示例代码**:
```python
import akshare as ak

stock_yjyg_em_df = ak.stock_yjyg_em(date="20190331")
print(stock_yjyg_em_df)
```

**标签**: stock, em, 股票数据, yjyg

---

#### ak.stock_yysj_em

- **描述**: 东方财富-数据中心-年报季报-预约披露时间
- **数据源**: https://data.eastmoney.com/bbsj/202003/yysj.html
- **使用限制**: 单次获取指定 symbol 和 date 的预约披露时间数据

**输入参数**:
- `symbol` (str)*: symbol="沪深A股"; choice of {'沪深A股', '沪市A股', '科创板', '深市A股', '创业板', '京市A股', 'ST板'}
- `date` (str)*: date="20200331"; choice of {"XXXX0331", "XXXX0630", "XXXX0930", "XXXX1231"}; 从 20081231 开始

**输出字段**:
- `序号` (int64): -
- `股票代码` (object): -
- `股票简称` (object): -
- `首次预约时间` (object): -
- `一次变更日期` (object): -
- `二次变更日期` (object): -
- `三次变更日期` (object): -
- `实际披露时间` (object): -

**示例代码**:
```python
import akshare as ak

stock_yysj_em_df = ak.stock_yysj_em(symbol="沪深A股", date="20211231")
print(stock_yysj_em_df)
```

**标签**: stock, yysj, em, 股票数据

---

#### ak.stock_report_disclosure

- **描述**: 巨潮资讯-数据-预约披露的数据
- **数据源**: http://www.cninfo.com.cn/new/commonUrl?url=data/yypl
- **使用限制**: 单次获取指定 market 和 period 的预约披露数据

**输入参数**:
- `market` (str)*: market="沪深京"; choice of {"沪深京", "深市", "深主板", "创业板", "沪市", "沪主板", "科创板", "北交所"}
- `period` (str)*: period="2021年报"; 近四期的财务报告; e.g., choice of {"2021一季", "2021半年报", "2021三季", "2021年报"}

**输出字段**:
- `股票代码` (object): -
- `股票简称` (object): -
- `首次预约` (object): -
- `初次变更` (object): -
- `二次变更` (object): -
- `三次变更` (object): -
- `实际披露` (object): -

**示例代码**:
```python
import akshare as ak

stock_report_disclosure_df = ak.stock_report_disclosure(market="沪深京", period="2022年报")
print(stock_report_disclosure_df)
```

**标签**: report, disclosure, stock, 股票数据

---

#### ak.stock_zh_a_disclosure_report_cninfo

- **描述**: 巨潮资讯-首页-公告查询-信息披露公告-沪深京
- **数据源**: http://www.cninfo.com.cn/new/commonUrl/pageOfSearch?url=disclosure/list/search
- **使用限制**: 单次获取指定 symbol 的信息披露公告数据

**输入参数**:
- `symbol` (str)*: symbol="000001"; 股票代码
- `market` (str)*: market="沪深京"; choice of {"沪深京", "港股", "三板", "基金", "债券", "监管", "预披露"}
- `keyword` (str)*: keyword=""; 关键词
- `category` (str)*: category=""; choice of {'年报', '半年报', '一季报', '三季报', '业绩预告', '权益分派', '董事会', '监事会', '股东大会', '日常经营', '公司治理', '中介报告', '首发', '增发', '股权激励', '配股', '解禁', '公司债', '可转债', '其他融资', '股权变动', '补充更正', '澄清致歉', '风险提示', '特别处理和退市', '退市整理期'}
- `start_date` (str)*: start_date="20230618"
- `end_date` (str)*: end_date="20231219"

**输出字段**:
- `代码` (object): -
- `简称` (object): -
- `公告标题` (object): -
- `公告时间` (object): -
- `公告链接` (object): -

**示例代码**:
```python
import akshare as ak

stock_zh_a_disclosure_report_cninfo_df = ak.stock_zh_a_disclosure_report_cninfo(symbol="000001", market="沪深京", category="公司治理", start_date="20230619", end_date="20231220")
print(stock_zh_a_disclosure_report_cninfo_df)
```

**标签**: report, disclosure, zh, stock, cninfo, 股票数据

---

#### ak.stock_zh_a_disclosure_relation_cninfo

- **描述**: 巨潮资讯-首页-公告查询-信息披露调研-沪深京
- **数据源**: http://www.cninfo.com.cn/new/commonUrl/pageOfSearch?url=disclosure/list/search
- **使用限制**: 单次获取指定 symbol 的信息披露调研数据

**输入参数**:
- `symbol` (str)*: symbol="000001"; 股票代码
- `market` (str)*: market="沪深京"; choice of {"沪深京", "港股", "三板", "基金", "债券", "监管", "预披露"}
- `start_date` (str)*: start_date="20230618"
- `end_date` (str)*: end_date="20231219"

**输出字段**:
- `代码` (object): -
- `简称` (object): -
- `公告标题` (object): -
- `公告时间` (object): -
- `公告链接` (object): -

**示例代码**:
```python
import akshare as ak

stock_zh_a_disclosure_relation_cninfo_df = ak.stock_zh_a_disclosure_relation_cninfo(symbol="000001", market="沪深京", start_date="20230619", end_date="20231220")
print(stock_zh_a_disclosure_relation_cninfo_df)
```

**标签**: disclosure, zh, relation, stock, cninfo, 股票数据

---

#### ak.stock_industry_category_cninfo

- **描述**: 巨潮资讯-数据-行业分类数据
- **数据源**: https://webapi.cninfo.com.cn/#/apiDoc
- **使用限制**: 单次获取指定 symbol 的行业分类数据

**输入参数**:
- `symbol` (str)*: symbol="巨潮行业分类标准"; choice of {"证监会行业分类标准", "巨潮行业分类标准", "申银万国行业分类标准", "新财富行业分类标准", "国资委行业分类标准", "巨潮产业细分标准", "天相行业分类标准", "全球行业分类标准"}

**输出字段**:
- `类目编码` (object): -
- `类目名称` (object): -
- `终止日期` (datetime64): -
- `行业类型` (object): -
- `行业类型编码` (object): -
- `类目名称英文` (object): -
- `父类编码` (object): -
- `分级` (int32): -

**示例代码**:
```python
import akshare as ak

stock_industry_category_cninfo_df = ak.stock_industry_category_cninfo(symbol="巨潮行业分类标准")
print(stock_industry_category_cninfo_df)
```

**标签**: industry, stock, cninfo, 股票数据, category

---

#### ak.stock_industry_change_cninfo

- **描述**: 巨潮资讯-数据-上市公司行业归属的变动情况
- **数据源**: http://webapi.cninfo.com.cn/#/apiDoc
- **使用限制**: 单次获取指定 symbol 在 start_date 和 end_date 之间的上市公司行业归属的变动情况数据

**输入参数**:
- `symbol` (str)*: symbol="002594"
- `start_date` (str)*: start_date="20091227"
- `end_date` (str)*: end_date="20220708"

**输出字段**:
- `新证券简称` (object): -
- `行业中类` (object): -
- `行业大类` (object): -
- `行业次类` (object): -
- `行业门类` (object): -
- `机构名称` (object): -
- `行业编码` (object): -
- `分类标准` (object): -
- `分类标准编码` (object): -
- `证券代码` (object): -
- `变更日期` (object): -

**示例代码**:
```python
import akshare as ak

stock_industry_change_cninfo_df = ak.stock_industry_change_cninfo(symbol="002594", start_date="20091227", end_date="20220708")
print(stock_industry_change_cninfo_df)
```

**标签**: industry, stock, change, cninfo, 股票数据

---

#### ak.stock_share_change_cninfo

- **描述**: 巨潮资讯-数据-公司股本变动
- **数据源**: https://webapi.cninfo.com.cn/#/apiDoc
- **使用限制**: 单次获取指定 symbol 在 start_date 和 end_date 之间的公司股本变动数据

**输入参数**:
- `symbol` (str)*: symbol="002594"
- `start_date` (str)*: start_date="20091227"
- `end_date` (str)*: end_date="20241021"

**输出字段**:
- `证券简称` (object): -
- `机构名称` (object): -
- `境外法人持股` (float64): -
- `证券投资基金持股` (float64): -
- `国家持股-受限` (float64): -
- `国有法人持股` (float64): -
- `配售法人股` (float64): -
- `发起人股份` (float64): -
- `未流通股份` (float64): -
- `其中：境外自然人持股` (float64): -
- `其他流通受限股份` (float64): -
- `其他流通股` (float64): -
- `外资持股-受限` (float64): -
- `内部职工股` (float64): -
- `境外上市外资股-H股` (float64): -
- `其中：境内法人持股` (float64): -
- `自然人持股` (float64): -
- `人民币普通股` (float64): -
- `国有法人持股-受限` (float64): -
- `一般法人持股` (float64): -
- `控股股东、实际控制人` (float64): -
- `其中：限售H股` (float64): -
- `变动原因` (object): -
- `公告日期` (object): -
- `境内法人持股` (float64): -
- `证券代码` (object): -
- `变动日期` (object): -
- `战略投资者持股` (float64): -
- `国家持股` (float64): -
- `其中：限售B股` (float64): -
- `其他未流通股` (float64): -
- `流通受限股份` (float64): -
- `优先股` (float64): -
- `高管股` (float64): -
- `总股本` (float64): -
- `其中：限售高管股` (float64): -
- `转配股` (float64): -
- `境内上市外资股-B股` (float64): -
- `其中：境外法人持股` (float64): -
- `募集法人股` (float64): -
- `已流通股份` (float64): -
- `其中：境内自然人持股` (float64): -
- `其他内资持股-受限` (float64): -
- `变动原因编码` (object): -

**示例代码**:
```python
import akshare as ak

stock_share_change_cninfo_df = ak.stock_share_change_cninfo(symbol="002594", start_date="20091227", end_date="20241021")
print(stock_share_change_cninfo_df)
```

**标签**: stock, change, share, cninfo, 股票数据

---

#### ak.stock_allotment_cninfo

- **描述**: 巨潮资讯-个股-配股实施方案
- **数据源**: http://webapi.cninfo.com.cn/#/dataBrowse
- **使用限制**: 单次获取指定 symbol 在 start_date 和 end_date 之间的公司股本变动数据

**输入参数**:
- `symbol` (str)*: symbol="600030"
- `start_date` (str)*: start_date="19700101"
- `end_date` (str)*: end_date="22220222"

**输出字段**:
- `记录标识` (int64): -
- `证券简称` (object): -
- `停牌起始日` (object): -
- `上市公告日期` (object): -
- `配股缴款起始日` (object): -
- `可转配股数量` (float64): -
- `停牌截止日` (object): -
- `实际配股数量` (float64): -
- `配股价格` (float64): -
- `配股比例` (float64): -
- `配股前总股本` (float64): -
- `每股配权转让费(元)` (float64): -
- `法人股实配数量` (float64): -
- `实际募资净额` (float64): -
- `大股东认购方式` (object): -
- `其他配售简称` (object): -
- `发行方式` (object): -
- `配股失败，退还申购款日期` (object): -
- `除权基准日` (object): -
- `预计发行费用` (float64): -
- `配股发行结果公告日` (object): -
- `证券代码` (object): -
- `配股权证交易截止日` (datetime64): -
- `其他股份实配数量` (float64): -
- `国家股实配数量` (float64): -
- `委托单位` (object): -
- `公众获转配数量` (float64): -
- `其他配售代码` (object): -
- `配售对象` (object): -
- `配股权证交易起始日` (datetime64): -
- `资金到账日` (datetime64): -
- `机构名称` (object): -
- `股权登记日` (object): -
- `实际募资总额` (float64): -
- `预计募集资金` (float64): -
- `大股东认购数量` (float64): -
- `公众股实配数量` (float64): -
- `转配股实配数量` (float64): -
- `承销费用` (float64): -
- `法人获转配数量` (float64): -
- `配股后流通股本` (float64): -
- `股票类别` (object): -
- `公众配售简称` (object): -
- `发行方式编码` (object): -
- `承销方式` (object): -
- `公告日期` (object): -
- `配股上市日` (object): -
- `配股缴款截止日` (object): -
- `承销余额(股)` (float64): -
- `预计配股数量` (float64): -
- `配股后总股本` (float64): -
- `职工股实配数量` (float64): -
- `承销方式编码` (object): -
- `发行费用总额` (float64): -
- `配股前流通股本` (float64): -
- `股票类别编码` (object): -
- `公众配售代码` (object): -

**示例代码**:
```python
import akshare as ak

stock_allotment_cninfo_df = ak.stock_allotment_cninfo(symbol="600030", start_date="19900101", end_date="20241022")
print(stock_allotment_cninfo_df)
```

**标签**: allotment, stock, cninfo, 股票数据

---

#### ak.stock_profile_cninfo

- **描述**: 巨潮资讯-个股-公司概况
- **数据源**: http://webapi.cninfo.com.cn/#/company
- **使用限制**: 单次获取指定 symbol 的公司概况

**输入参数**:
- `symbol` (str)*: symbol="600030"

**输出字段**:
- `公司名称` (object): -
- `英文名称` (object): -
- `曾用简称` (object): -
- `A股代码` (object): -
- `A股简称` (object): -
- `B股代码` (object): -
- `B股简称` (object): -
- `H股代码` (object): -
- `H股简称` (object): -
- `入选指数` (object): -
- `所属市场` (object): -
- `所属行业` (object): -
- `法人代表` (object): -
- `注册资金` (object): -
- `成立日期` (object): -
- `上市日期` (object): -
- `官方网站` (object): -
- `电子邮箱` (object): -
- `联系电话` (object): -
- `传真` (object): -
- `注册地址` (object): -
- `办公地址` (object): -
- `邮政编码` (object): -
- `主营业务` (object): -
- `经营范围` (object): -
- `机构简介` (object): -

**示例代码**:
```python
import akshare as ak

stock_profile_cninfo_df = ak.stock_profile_cninfo(symbol="600030")
print(stock_profile_cninfo_df)
```

**标签**: profile, stock, cninfo, 股票数据

---

#### ak.stock_ipo_summary_cninfo

- **描述**: 巨潮资讯-个股-上市相关
- **数据源**: https://webapi.cninfo.com.cn/#/company
- **使用限制**: 单次获取指定 symbol 的上市相关数据

**输入参数**:
- `symbol` (str)*: symbol="600030"

**输出字段**:
- `股票代码` (object): -
- `招股公告日期` (object): -
- `中签率公告日` (object): -
- `每股面值` (float64): 注意单位: 元
- `总发行数量` (float64): 注意单位: 万股
- `发行前每股净资产` (float64): 注意单位: 元
- `摊薄发行市盈率` (float64): -
- `募集资金净额` (float64): 注意单位: 万元
- `上网发行日期` (object): -
- `上市日期` (object): -
- `发行价格` (float64): 注意单位: 元
- `发行费用总额` (float64): 注意单位: 万元
- `发行后每股净资产` (float64): 注意单位: 元
- `上网发行中签率` (float64): 注意单位: %
- `主承销商` (float64): -

**示例代码**:
```python
import akshare as ak

stock_ipo_summary_cninfo_df = ak.stock_ipo_summary_cninfo(symbol="600030")
print(stock_ipo_summary_cninfo_df)
```

**标签**: summary, stock, ipo, cninfo, 股票数据

---

#### ak.stock_zcfz_em

- **描述**: 东方财富-数据中心-年报季报-业绩快报-资产负债表
- **数据源**: https://data.eastmoney.com/bbsj/202003/zcfz.html
- **使用限制**: 单次获取指定 date 的资产负债表数据

**输入参数**:
- `date` (str)*: date="20240331"; choice of {"XXXX0331", "XXXX0630", "XXXX0930", "XXXX1231"}; 从 20081231 开始

**输出字段**:
- `序号` (int64): -
- `股票代码` (object): -
- `股票简称` (object): -
- `资产-货币资金` (float64): 注意单位: 元
- `资产-应收账款` (float64): 注意单位: 元
- `资产-存货` (float64): 注意单位: 元
- `资产-总资产` (float64): 注意单位: 元
- `资产-总资产同比` (float64): 注意单位: %
- `负债-应付账款` (float64): 注意单位: 元
- `负债-总负债` (float64): 注意单位: 元
- `负债-预收账款` (float64): 注意单位: 元
- `负债-总负债同比` (float64): 注意单位: %
- `资产负债率` (float64): 注意单位: %
- `股东权益合计` (float64): 注意单位: 元
- `公告日期` (object): -

**示例代码**:
```python
import akshare as ak

stock_zcfz_em_df = ak.stock_zcfz_em(date="20240331")
print(stock_zcfz_em_df)
```

**标签**: zcfz, stock, em, 股票数据

---

#### ak.stock_zcfz_bj_em

- **描述**: 东方财富-数据中心-年报季报-业绩快报-资产负债表
- **数据源**: https://data.eastmoney.com/bbsj/202003/zcfz.html
- **使用限制**: 单次获取指定 date 的资产负债表数据

**输入参数**:
- `date` (str)*: date="20240331"; choice of {"XXXX0331", "XXXX0630", "XXXX0930", "XXXX1231"}; 从 20081231 开始

**输出字段**:
- `序号` (int64): -
- `股票代码` (object): -
- `股票简称` (object): -
- `资产-货币资金` (float64): 注意单位: 元
- `资产-应收账款` (float64): 注意单位: 元
- `资产-存货` (float64): 注意单位: 元
- `资产-总资产` (float64): 注意单位: 元
- `资产-总资产同比` (float64): 注意单位: %
- `负债-应付账款` (float64): 注意单位: 元
- `负债-总负债` (float64): 注意单位: 元
- `负债-预收账款` (float64): 注意单位: 元
- `负债-总负债同比` (float64): 注意单位: %
- `资产负债率` (float64): 注意单位: %
- `股东权益合计` (float64): 注意单位: 元
- `公告日期` (object): -

**示例代码**:
```python
import akshare as ak

stock_zcfz_bj_em_df = ak.stock_zcfz_bj_em(date="20240331")
print(stock_zcfz_bj_em_df)
```

**标签**: stock, 股票数据, bj, zcfz, em

---

#### ak.stock_lrb_em

- **描述**: 东方财富-数据中心-年报季报-业绩快报-利润表
- **数据源**: http://data.eastmoney.com/bbsj/202003/lrb.html
- **使用限制**: 单次获取指定 date 的利润表数据

**输入参数**:
- `date` (str)*: date="20240331"; choice of {"XXXX0331", "XXXX0630", "XXXX0930", "XXXX1231"}; 从 20120331 开始

**输出字段**:
- `序号` (int64): -
- `股票代码` (object): -
- `股票简称` (object): -
- `净利润` (float64): 注意单位: 元
- `净利润同比` (float64): 注意单位: %
- `营业总收入` (float64): 注意单位: 元
- `营业总收入同比` (float64): 注意单位: %
- `营业总支出-营业支出` (float64): 注意单位: 元
- `营业总支出-销售费用` (float64): 注意单位: 元
- `营业总支出-管理费用` (float64): 注意单位: 元
- `营业总支出-财务费用` (float64): 注意单位: 元
- `营业总支出-营业总支出` (float64): 注意单位: 元
- `营业利润` (float64): 注意单位: 元
- `利润总额` (float64): 注意单位: 元
- `公告日期` (object): -

**示例代码**:
```python
import akshare as ak

stock_lrb_em_df = ak.stock_lrb_em(date="20240331")
print(stock_lrb_em_df)
```

**标签**: stock, lrb, em, 股票数据

---

#### ak.stock_xjll_em

- **描述**: 东方财富-数据中心-年报季报-业绩快报-现金流量表
- **数据源**: http://data.eastmoney.com/bbsj/202003/xjll.html
- **使用限制**: 单次获取指定 date 的现金流量表数据

**输入参数**:
- `date` (str)*: date="20200331"; choice of {"XXXX0331", "XXXX0630", "XXXX0930", "XXXX1231"}; 从 20081231 开始

**输出字段**:
- `序号` (int64): -
- `股票代码` (object): -
- `股票简称` (object): -
- `净现金流-净现金流` (float64): 注意单位: 元
- `净现金流-同比增长` (float64): 注意单位: %
- `经营性现金流-现金流量净额` (float64): 注意单位: 元
- `经营性现金流-净现金流占比` (float64): 注意单位: %
- `投资性现金流-现金流量净额` (float64): 注意单位: 元
- `投资性现金流-净现金流占比` (float64): 注意单位: %
- `融资性现金流-现金流量净额` (float64): 注意单位: 元
- `融资性现金流-净现金流占比` (float64): 注意单位: %
- `公告日期` (object): -

**示例代码**:
```python
import akshare as ak

stock_xjll_em_df = ak.stock_xjll_em(date="20240331")
print(stock_xjll_em_df)
```

**标签**: xjll, stock, em, 股票数据

---

#### ak.stock_ggcg_em

- **描述**: 东方财富网-数据中心-特色数据-高管持股
- **数据源**: http://data.eastmoney.com/executive/gdzjc.html
- **使用限制**: 单次获取所有高管持股数据数据

**输入参数**:
- `symbol` (str)*: symbol="全部"; choice of {"全部", "股东增持", "股东减持"}

**输出字段**:
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `股东名称` (object): -
- `持股变动信息-增减` (float64): -
- `持股变动信息-变动数量` (float64): 注意单位: 万股
- `持股变动信息-占总股本比例` (float64): 注意单位: %
- `持股变动信息-占流通股比例` (float64): 注意单位: %
- `变动后持股情况-持股总数` (float64): 注意单位: 万股
- `变动后持股情况-占总股本比例` (float64): 注意单位: %
- `变动后持股情况-持流通股数` (float64): 注意单位: 万股
- `变动后持股情况-占流通股比例` (float64): 注意单位: %
- `变动开始日` (object): -
- `变动截止日` (object): -
- `公告日` (object): -

**示例代码**:
```python
import akshare as ak

stock_ggcg_em_df = ak.stock_ggcg_em(symbol="全部")
print(stock_ggcg_em_df)
```

**标签**: stock, ggcg, em, 股票数据

---

#### ak.stock_fhps_em

- **描述**: 东方财富-数据中心-年报季报-分红配送
- **数据源**: https://data.eastmoney.com/yjfp/
- **使用限制**: 单次获取指定日期的分红配送数据

**输入参数**:
- `date` (str)*: date="20231231"; choice of {"XXXX0630", "XXXX1231"}; 从 19901231 开始

**输出字段**:
- `代码` (object): -
- `名称` (object): -
- `送转股份-送转总比例` (float64): -
- `送转股份-送转比例` (float64): -
- `送转股份-转股比例` (float64): -
- `现金分红-现金分红比例` (float64): -
- `现金分红-股息率` (float64): -
- `每股收益` (float64): -
- `每股净资产` (float64): -
- `每股公积金` (float64): -
- `每股未分配利润` (float64): -
- `净利润同比增长` (float64): -
- `总股本` (int64): -
- `预案公告日` (object): -
- `股权登记日` (object): -
- `除权除息日` (object): -
- `方案进度` (object): -
- `最新公告日期` (object): -

**示例代码**:
```python
import akshare as ak

stock_fhps_em_df = ak.stock_fhps_em(date="20231231")
print(stock_fhps_em_df)
```

**标签**: stock, fhps, em, 股票数据

---

#### ak.stock_fhps_detail_em

- **描述**: 东方财富网-数据中心-分红送配-分红送配详情
- **数据源**: https://data.eastmoney.com/yjfp/detail/300073.html
- **使用限制**: 单次获取指定 symbol 的分红配送详情数据

**输入参数**:
- `symbol` (str)*: symbol="300073"

**输出字段**:
- `报告期` (object): -
- `业绩披露日期` (object): -
- `送转股份-送转总比例` (float64): -
- `送转股份-送股比例` (float64): -
- `送转股份-转股比例` (float64): -
- `现金分红-现金分红比例` (float64): -
- `现金分红-现金分红比例描述` (object): -
- `现金分红-股息率` (float64): -
- `每股收益` (float64): -
- `每股净资产` (float64): -
- `每股公积金` (float64): -
- `每股未分配利润` (float64): -
- `净利润同比增长` (float64): -
- `总股本` (int64): -
- `预案公告日` (object): -
- `股权登记日` (object): -
- `除权除息日` (object): -
- `方案进度` (object): -
- `最新公告日期` (object): -

**示例代码**:
```python
import akshare as ak

stock_fhps_detail_em_df = ak.stock_fhps_detail_em(symbol="300073")
print(stock_fhps_detail_em_df)
```

**标签**: detail, stock, fhps, 股票数据, em

---

#### ak.stock_fhps_detail_ths

- **描述**: 同花顺-分红情况
- **数据源**: https://basic.10jqka.com.cn/new/603444/bonus.html
- **使用限制**: 单次获取指定 symbol 的分红情况数据

**输入参数**:
- `symbol` (str)*: symbol="603444"; 兼容 A 股和 B 股

**输出字段**:
- `报告期` (object): -
- `董事会日期` (object): -
- `股东大会预案公告日期` (object): -
- `实施公告日` (object): -
- `分红方案说明` (object): -
- `A股股权登记日` (object): 注意: 根据 A 股和 B 股变化
- `A股除权除息日` (object): 注意: 根据 A 股和 B 股变化
- `分红总额` (object): -
- `方案进度` (object): -
- `股利支付率` (object): -
- `税前分红率` (object): -

**示例代码**:
```python
import akshare as ak

stock_fhps_detail_ths_df = ak.stock_fhps_detail_ths(symbol="603444")
print(stock_fhps_detail_ths_df)
```

**标签**: ths, stock, fhps, 股票数据, detail

---

#### ak.stock_hk_fhpx_detail_ths

- **描述**: 同花顺-港股-分红派息
- **数据源**: https://stockpage.10jqka.com.cn/HK0700/bonus/
- **使用限制**: 单次获取指定股票的分红派息数据

**输入参数**:
- `symbol` (str)*: symbol="0700"; 港股代码

**输出字段**:
- `公告日期` (object): -
- `方案` (object): -
- `除净日` (object): -
- `派息日` (object): -
- `过户日期起止日-起始` (object): -
- `过户日期起止日-截止` (object): -
- `类型` (object): -
- `进度` (object): -
- `以股代息` (object): -

**示例代码**:
```python
import akshare as ak

stock_hk_fhpx_detail_ths_df = ak.stock_hk_fhpx_detail_ths(symbol="0700")
print(stock_hk_fhpx_detail_ths_df)
```

**标签**: ths, stock, hk, fhpx, 股票数据, detail

---

#### ak.stock_fund_flow_individual

- **描述**: 同花顺-数据中心-资金流向-个股资金流
- **数据源**: https://data.10jqka.com.cn/funds/ggzjl/#refCountId=data_55f13c2c_254
- **使用限制**: 单次获取指定 symbol 的概念资金流数据

**输入参数**:
- `symbol` (str)*: symbol="即时"; choice of {“即时”, "3日排行", "5日排行", "10日排行", "20日排行"}

**输出字段**:
- `序号` (int32): -
- `股票代码` (int64): -
- `股票简称` (object): -
- `最新价` (float64): -
- `涨跌幅` (object): 注意单位: %
- `换手率` (object): -
- `流入资金` (object): 注意单位: 元
- `流出资金` (object): 注意单位: 元
- `净额` (object): 注意单位: 元
- `成交额` (object): 注意单位: 元

**示例代码**:
```python
import akshare as ak

stock_fund_flow_individual_df = ak.stock_fund_flow_individual(symbol="即时")
print(stock_fund_flow_individual_df)
```

**标签**: stock, individual, 股票数据, fund, flow

---

#### ak.stock_fund_flow_concept

- **描述**: 同花顺-数据中心-资金流向-概念资金流
- **数据源**: https://data.10jqka.com.cn/funds/gnzjl/#refCountId=data_55f13c2c_254
- **使用限制**: 单次获取指定 symbol 的概念资金流数据

**输入参数**:
- `symbol` (str)*: symbol="即时"; choice of {“即时”, "3日排行", "5日排行", "10日排行", "20日排行"}

**输出字段**:
- `序号` (int32): -
- `行业` (object): -
- `行业指数` (float64): -
- `行业-涨跌幅` (float64): 注意单位: %
- `流入资金` (float64): 注意单位: 亿
- `流出资金` (float64): 注意单位: 亿
- `净额` (float64): 注意单位: 亿
- `公司家数` (float64): -
- `领涨股` (object): -
- `领涨股-涨跌幅` (float64): 注意单位: %
- `当前价` (float64): 注意单位: 元

**示例代码**:
```python
import akshare as ak

stock_fund_flow_concept_df = ak.stock_fund_flow_concept(symbol="即时")
print(stock_fund_flow_concept_df)
```

**标签**: stock, concept, 股票数据, fund, flow

---

#### ak.stock_fund_flow_industry

- **描述**: 同花顺-数据中心-资金流向-行业资金流
- **数据源**: http://data.10jqka.com.cn/funds/hyzjl/#refCountId=data_55f13c2c_254
- **使用限制**: 单次获取指定 symbol 的行业资金流数据

**输入参数**:
- `symbol` (str)*: symbol="即时"; choice of {“即时”, "3日排行", "5日排行", "10日排行", "20日排行"}

**输出字段**:
- `序号` (int32): -
- `行业` (object): -
- `行业指数` (float64): -
- `行业-涨跌幅` (object): 注意单位: %
- `流入资金` (float64): 注意单位: 亿
- `流出资金` (float64): 注意单位: 亿
- `净额` (float64): 注意单位: 亿
- `公司家数` (float64): -
- `领涨股` (object): -
- `领涨股-涨跌幅` (object): 注意单位: %
- `当前价` (float64): -

**示例代码**:
```python
import akshare as ak

stock_fund_flow_industry_df = ak.stock_fund_flow_industry(symbol="即时")
print(stock_fund_flow_industry_df)
```

**标签**: industry, stock, 股票数据, fund, flow

---

#### ak.stock_fund_flow_big_deal

- **描述**: 同花顺-数据中心-资金流向-大单追踪
- **数据源**: https://data.10jqka.com.cn/funds/ddzz
- **使用限制**: 单次获取当前时点的所有大单追踪数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `成交时间` (object): -
- `股票代码` (int64): -
- `股票简称` (object): -
- `成交价格` (float64): -
- `成交量` (int64): 注意单位: 股
- `成交额` (float64): 注意单位: 万元
- `大单性质` (object): -
- `涨跌幅` (object): -
- `涨跌额` (object): -

**示例代码**:
```python
import akshare as ak

stock_fund_flow_big_deal_df = ak.stock_fund_flow_big_deal()
print(stock_fund_flow_big_deal_df)
```

**标签**: big, stock, deal, 股票数据, fund, flow

---

#### ak.stock_individual_fund_flow

- **描述**: 东方财富网-数据中心-个股资金流向
- **数据源**: https://data.eastmoney.com/zjlx/detail.html
- **使用限制**: 单次获取指定市场和股票的近 100 个交易日的资金流数据

**输入参数**:
- `stock` (str)*: stock="000425"; 股票代码
- `market` (str)*: market="sh"; 上海证券交易所: sh, 深证证券交易所: sz, 北京证券交易所: bj

**输出字段**:
- `日期` (object): -
- `收盘价` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `主力净流入-净额` (float64): -
- `主力净流入-净占比` (float64): 注意单位: %
- `超大单净流入-净额` (float64): -
- `超大单净流入-净占比` (float64): 注意单位: %
- `大单净流入-净额` (float64): -
- `大单净流入-净占比` (float64): 注意单位: %
- `中单净流入-净额` (float64): -
- `中单净流入-净占比` (float64): 注意单位: %
- `小单净流入-净额` (float64): -
- `小单净流入-净占比` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_individual_fund_flow_df = ak.stock_individual_fund_flow(stock="600094", market="sh")
print(stock_individual_fund_flow_df)
```

**标签**: stock, 股票数据, individual, flow, fund

---

#### ak.stock_individual_fund_flow_rank

- **描述**: 东方财富网-数据中心-资金流向-排名
- **数据源**: http://data.eastmoney.com/zjlx/detail.html
- **使用限制**: 单次获取指定类型的个股资金流排名数据

**输入参数**:
- `indicator` (str)*: indicator="今日"; choice {"今日", "3日", "5日", "10日"}

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `今日涨跌幅` (float64): 注意单位: %
- `今日主力净流入-净额` (float64): -
- `今日主力净流入-净占比` (float64): 注意单位: %
- `今日超大单净流入-净额` (float64): -
- `今日超大单净流入-净占比` (float64): 注意单位: %
- `今日大单净流入-净额` (float64): -
- `今日大单净流入-净占比` (float64): 注意单位: %
- `今日中单净流入-净额` (float64): -
- `今日中单净流入-净占比` (float64): 注意单位: %
- `今日小单净流入-净额` (float64): -
- `今日小单净流入-净占比` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_individual_fund_flow_rank_df = ak.stock_individual_fund_flow_rank(indicator="今日")
print(stock_individual_fund_flow_rank_df)
```

**标签**: stock, rank, 股票数据, individual, flow, fund

---

#### ak.stock_market_fund_flow

- **描述**: 东方财富网-数据中心-资金流向-大盘
- **数据源**: https://data.eastmoney.com/zjlx/dpzjlx.html
- **使用限制**: 单次获取大盘资金流向历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `上证-收盘价` (float64): -
- `上证-涨跌幅` (float64): 注意单位: %
- `深证-收盘价` (float64): -
- `深证-涨跌幅` (float64): 注意单位: %
- `主力净流入-净额` (float64): -
- `主力净流入-净占比` (float64): 注意单位: %
- `超大单净流入-净额` (float64): -
- `超大单净流入-净占比` (float64): 注意单位: %
- `大单净流入-净额` (float64): -
- `大单净流入-净占比` (float64): 注意单位: %
- `中单净流入-净额` (float64): -
- `中单净流入-净占比` (float64): 注意单位: %
- `小单净流入-净额` (float64): -
- `小单净流入-净占比` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_market_fund_flow_df = ak.stock_market_fund_flow()
print(stock_market_fund_flow_df)
```

**标签**: stock, market, 股票数据, fund, flow

---

#### ak.stock_sector_fund_flow_rank

- **描述**: 东方财富网-数据中心-资金流向-板块资金流-排名
- **数据源**: https://data.eastmoney.com/bkzj/hy.html
- **使用限制**: 单次获取指定板块的指定期限的资金流排名数据

**输入参数**:
- `indicator` (str)*: indicator="今日"; choice of {"今日", "5日", "10日"}
- `sector_type` (str)*: sector_type="行业资金流"; choice of {"行业资金流", "概念资金流", "地域资金流"}

**输出字段**:
- `序号` (int64): -
- `名称` (object): -
- `今日涨跌幅` (float64): 注意单位: %
- `主力净流入-净额` (float64): -
- `主力净流入-净占比` (float64): 注意单位: %
- `超大单净流入-净额` (float64): -
- `超大单净流入-净占比` (float64): 注意单位: %
- `大单净流入-净额` (float64): -
- `大单净流入-净占比` (float64): 注意单位: %
- `中单净流入-净额` (float64): -
- `中单净流入-净占比` (float64): 注意单位: %
- `小单净流入-净额` (float64): -
- `小单净流入-净占比` (float64): 注意单位: %
- `主力净流入最大股` (object): -

**示例代码**:
```python
import akshare as ak

stock_sector_fund_flow_rank_df = ak.stock_sector_fund_flow_rank(indicator="今日", sector_type="行业资金流")
print(stock_sector_fund_flow_rank_df)
```

**标签**: stock, rank, 股票数据, sector, flow, fund

---

#### ak.stock_main_fund_flow

- **描述**: 东方财富网-数据中心-资金流向-主力净流入排名
- **数据源**: https://data.eastmoney.com/zjlx/list.html
- **使用限制**: 单次获取指定 symbol 的主力净流入排名数据

**输入参数**:
- `symbol` (str)*: symbol="全部股票"；choice of {"全部股票", "沪深A股", "沪市A股", "科创板", "深市A股", "创业板", "沪市B股", "深市B股"}

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `今日排行榜-主力净占比` (float64): 注意单位: %
- `今日排行榜-今日排名` (float64): -
- `今日排行榜-今日涨跌` (float64): 注意单位: %
- `5日排行榜-主力净占比` (float64): 注意单位: %
- `5日排行榜-5日排名` (int64): -
- `5日排行榜-5日涨跌` (float64): 注意单位: %
- `10日排行榜-主力净占比` (float64): 注意单位: %
- `10日排行榜-10日排名` (int64): -
- `10日排行榜-10日涨跌` (float64): 注意单位: %
- `所属板块` (object): -

**示例代码**:
```python
import akshare as ak

stock_main_fund_flow_df = ak.stock_main_fund_flow(symbol="全部股票")
print(stock_main_fund_flow_df)
```

**标签**: stock, main, 股票数据, fund, flow

---

#### ak.stock_sector_fund_flow_summary

- **描述**: 东方财富网-数据中心-资金流向-行业资金流-xx行业个股资金流
- **数据源**: https://data.eastmoney.com/bkzj/BK1034.html
- **使用限制**: 单次获取指定 symbol 的个股资金流

**输入参数**:
- `symbol` (str)*: symbol="电源设备"
- `indicator` (str)*: indicator="今日"; choice of {"今日", "5日", "10日"}

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `今日涨跌幅` (float64): 注意单位: %
- `今日主力净流入-净额` (float64): -
- `今日主力净流入-净占比` (float64): 注意单位: %
- `今日超大单净流入-净额` (float64): -
- `今日超大单净流入-净占比` (float64): 注意单位: %
- `今日大单净流入-净额` (float64): -
- `今日大单净流入-净占比` (float64): 注意单位: %
- `今日中单净流入-净额` (float64): -
- `今日中单净流入-净占比` (float64): 注意单位: %
- `今日小单净流入-净额` (float64): -
- `今日小单净流入-净占比` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_sector_fund_flow_summary_df = ak.stock_sector_fund_flow_summary(symbol="电源设备", indicator="今日")
print(stock_sector_fund_flow_summary_df)
```

**标签**: summary, stock, 股票数据, sector, flow, fund

---

#### ak.stock_sector_fund_flow_hist

- **描述**: 东方财富网-数据中心-资金流向-行业资金流-行业历史资金流
- **数据源**: https://data.eastmoney.com/bkzj/BK1034.html
- **使用限制**: 单次获取指定行业的行业历史资金流数据

**输入参数**:
- `symbol` (str)*: symbol="汽车服务"

**输出字段**:
- `日期` (object): 注意单位: %
- `主力净流入-净额` (float64): -
- `主力净流入-净占比` (float64): 注意单位: %
- `超大单净流入-净额` (float64): -
- `超大单净流入-净占比` (float64): 注意单位: %
- `大单净流入-净额` (float64): -
- `大单净流入-净占比` (float64): 注意单位: %
- `中单净流入-净额` (float64): -
- `中单净流入-净占比` (float64): 注意单位: %
- `小单净流入-净额` (float64): -
- `小单净流入-净占比` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_sector_fund_flow_hist_df = ak.stock_sector_fund_flow_hist(symbol="汽车服务")
print(stock_sector_fund_flow_hist_df)
```

**标签**: stock, 历史, 股票数据, hist, sector, flow, fund

---

#### ak.stock_concept_fund_flow_hist

- **描述**: 东方财富网-数据中心-资金流向-概念资金流-概念历史资金流
- **数据源**: https://data.eastmoney.com/bkzj/BK0574.html
- **使用限制**: 单次获取指定 symbol 的近期概念历史资金流数据

**输入参数**:
- `symbol` (str)*: symbol="数据要素"

**输出字段**:
- `日期` (object): 注意单位: %
- `主力净流入-净额` (float64): -
- `主力净流入-净占比` (float64): 注意单位: %
- `超大单净流入-净额` (float64): -
- `超大单净流入-净占比` (float64): 注意单位: %
- `大单净流入-净额` (float64): -
- `大单净流入-净占比` (float64): 注意单位: %
- `中单净流入-净额` (float64): -
- `中单净流入-净占比` (float64): 注意单位: %
- `小单净流入-净额` (float64): -
- `小单净流入-净占比` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_concept_fund_flow_hist_df = ak.stock_concept_fund_flow_hist(symbol="数据要素")
print(stock_concept_fund_flow_hist_df)
```

**标签**: stock, concept, 历史, 股票数据, hist, fund, flow

---

#### ak.stock_cyq_em

- **描述**: 东方财富网-概念板-行情中心-日K-筹码分布
- **数据源**: https://quote.eastmoney.com/concept/sz000001.html
- **使用限制**: 单次返回指定 symbol 和 adjust 的近 90 个交易日数据

**输入参数**:
- `symbol` (str)*: symbol="000001"; 股票代码
- `adjust` (str)*: adjust=""; choice of {"qfq": "前复权", "hfq": "后复权", "": "不复权"}

**输出字段**:
- `日期` (object): -
- `获利比例` (float64): -
- `平均成本` (float64): -
- `90成本-低` (float64): -
- `90成本-高` (float64): -
- `90集中度` (float64): -
- `70成本-低` (float64): -
- `70成本-高` (float64): -
- `70集中度` (float64): -

**示例代码**:
```python
import akshare as ak

stock_cyq_em_df = ak.stock_cyq_em(symbol="000001", adjust="")
print(stock_cyq_em_df)
```

**标签**: em, stock, cyq, 股票数据, 行情

---

#### ak.stock_gddh_em

- **描述**: 东方财富网-数据中心-股东大会
- **数据源**: https://data.eastmoney.com/gddh/
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `代码` (object): -
- `简称` (object): -
- `股东大会名称` (object): -
- `召开开始日` (object): -
- `股权登记日` (object): -
- `现场登记日` (object): -
- `网络投票时间-开始日` (object): -
- `网络投票时间-结束日` (object): -
- `决议公告日` (object): -
- `公告日` (object): -
- `序列号` (object): -
- `提案` (object): -

**示例代码**:
```python
import akshare as ak

stock_gddh_em_df = ak.stock_gddh_em()
print(stock_gddh_em_df)
```

**标签**: stock, em, gddh, 股票数据

---

#### ak.stock_zdhtmx_em

- **描述**: 东方财富网-数据中心-重大合同-重大合同明细
- **数据源**: https://data.eastmoney.com/zdht/mx.html
- **使用限制**: 单次返回指定 start_date 和 end_date 的所有数据

**输入参数**:
- `start_date` (str)*: start_date="20200819"
- `end_date` (str)*: end_date="20230819"

**输出字段**:
- `序号` (int64): -
- `股票代码` (object): -
- `股票简称` (object): -
- `签署主体` (object): -
- `签署主体-与上市公司关系` (object): -
- `其他签署方` (object): -
- `其他签署方-与上市公司关系` (object): -
- `合同类型` (object): -
- `合同名称` (object): -
- `合同金额` (float64): -
- `上年度营业收入` (float64): -
- `占上年度营业收入比例` (float64): -
- `最新财务报表的营业收入` (float64): -
- `签署日期` (object): -
- `公告日期` (object): -

**示例代码**:
```python
import akshare as ak

stock_zdhtmx_em_df = ak.stock_zdhtmx_em(start_date="20220819", end_date="20230819")
print(stock_zdhtmx_em_df)
```

**标签**: zdhtmx, stock, em, 股票数据

---

#### ak.stock_research_report_em

- **描述**: 东方财富网-数据中心-研究报告-个股研报
- **数据源**: https://data.eastmoney.com/report/stock.jshtml
- **使用限制**: 单次返回指定 symbol 的所有数据

**输入参数**:
- `symbol` (str)*: symbol="000001"

**输出字段**:
- `序号` (int64): -
- `股票代码` (object): -
- `股票简称` (object): -
- `报告名称` (object): -
- `东财评级` (object): -
- `机构` (object): -
- `近一月个股研报数` (int64): -
- `2024-盈利预测-收益` (float64): -
- `2024-盈利预测-市盈率` (float64): -
- `2025-盈利预测-收益` (float64): -
- `2025-盈利预测-市盈率` (float64): -
- `2026-盈利预测-收益` (float64): -
- `2026-盈利预测-市盈率` (float64): -
- `行业` (object): -
- `日期` (object): -
- `报告PDF链接` (object): -

**示例代码**:
```python
import akshare as ak

stock_research_report_em_df = ak.stock_research_report_em(symbol="000001")
print(stock_research_report_em_df)
```

**标签**: report, stock, research, 股票数据, em

---

#### ak.stock_notice_report

- **描述**: 东方财富网-数据中心-公告大全-沪深京 A 股公告
- **数据源**: https://data.eastmoney.com/notices/hsa/5.html
- **使用限制**: 单次获取指定 symbol 和 date 的数据

**输入参数**:
- `symbol` (str)*: symbol='财务报告'; choice of {"全部", "重大事项", "财务报告", "融资公告", "风险提示", "资产重组", "信息变更", "持股变动"}
- `date` (str)*: date="20220511"; 指定日期

**输出字段**:
- `代码` (object): -
- `名称` (object): -
- `公告标题` (object): -
- `公告类型` (object): -
- `公告日期` (object): -
- `网址` (object): -

**示例代码**:
```python
import akshare as ak

stock_notice_report_df = ak.stock_notice_report(symbol='财务报告', date="20240613")
print(stock_notice_report_df)
```

**标签**: report, stock, notice, 股票数据

---

#### ak.stock_financial_report_sina

- **描述**: 新浪财经-财务报表-三大报表
- **数据源**: https://vip.stock.finance.sina.com.cn/corp/go.php/vFD_FinanceSummary/stockid/600600/displaytype/4.phtml?source=fzb&qq-pf-to=pcqq.group
- **使用限制**: 单次获取指定报表的所有年份数据的历史数据

**输入参数**:
- `stock` (str)*: stock="sh600600"; 带市场标识的股票代码
- `symbol` (str)*: symbol="现金流量表"; choice of {"资产负债表", "利润表", "现金流量表"}

**输出字段**:
- `报告日` (object): 报告日期
- `流动资产` (object): -
- `...` (object): -
- `类型` (object): -
- `更新日期` (object): -

**示例代码**:
```python
import akshare as ak

stock_financial_report_sina_df = ak.stock_financial_report_sina(stock="sh600600", symbol="资产负债表")
print(stock_financial_report_sina_df)
```

**标签**: report, financial, stock, 股票数据, sina

---

#### ak.stock_balance_sheet_by_report_em

- **描述**: 东方财富-股票-财务分析-资产负债表-按报告期
- **数据源**: https://emweb.securities.eastmoney.com/PC_HSF10/NewFinanceAnalysis/Index?type=web&code=sh600519#lrb-0
- **使用限制**: 单次获取指定 symbol 的资产负债表-按报告期数据

**输入参数**:
- `symbol` (str)*: symbol="SH600519"; 股票代码

**输出字段**:
- `-` (-): 319 项，不逐一列出

**示例代码**:
```python
import akshare as ak

stock_balance_sheet_by_report_em_df = ak.stock_balance_sheet_by_report_em(symbol="SH600519")
print(stock_balance_sheet_by_report_em_df)
```

**标签**: report, by, 股票, stock, balance, sheet, 股票数据, em

---

#### ak.stock_balance_sheet_by_yearly_em

- **描述**: 东方财富-股票-财务分析-资产负债表-按年度
- **数据源**: https://emweb.securities.eastmoney.com/PC_HSF10/NewFinanceAnalysis/Index?type=web&code=sh600519#lrb-0
- **使用限制**: 单次获取指定 symbol 的资产负债表-按年度数据

**输入参数**:
- `symbol` (str)*: symbol="SH600519"; 股票代码

**输出字段**:
- `-` (-): 319 项，不逐一列出

**示例代码**:
```python
import akshare as ak

stock_balance_sheet_by_yearly_em_df = ak.stock_balance_sheet_by_yearly_em(symbol="SH600519")
print(stock_balance_sheet_by_yearly_em_df)
```

**标签**: by, 股票, stock, balance, sheet, 股票数据, yearly, em

---

#### ak.stock_profit_sheet_by_report_em

- **描述**: 东方财富-股票-财务分析-利润表-报告期
- **数据源**: https://emweb.securities.eastmoney.com/PC_HSF10/NewFinanceAnalysis/Index?type=web&code=sh600519#lrb-0
- **使用限制**: 单次获取指定 symbol 的利润表-报告期数据

**输入参数**:
- `symbol` (str)*: symbol="SH600519"; 股票代码

**输出字段**:
- `-` (-): 203 项，不逐一列出

**示例代码**:
```python
import akshare as ak

stock_profit_sheet_by_report_em_df = ak.stock_profit_sheet_by_report_em(symbol="SH600519")
print(stock_profit_sheet_by_report_em_df)
```

**标签**: report, by, 股票, stock, sheet, profit, 股票数据, em

---

#### ak.stock_profit_sheet_by_yearly_em

- **描述**: 东方财富-股票-财务分析-利润表-按年度
- **数据源**: https://emweb.securities.eastmoney.com/PC_HSF10/NewFinanceAnalysis/Index?type=web&code=sh600519#lrb-0
- **使用限制**: 单次获取指定 symbol 的利润表-按年度数据

**输入参数**:
- `symbol` (str)*: symbol="SH600519"; 股票代码

**输出字段**:
- `-` (-): 203 项，不逐一列出

**示例代码**:
```python
import akshare as ak

stock_profit_sheet_by_yearly_em_df = ak.stock_profit_sheet_by_yearly_em(symbol="SH600519")
print(stock_profit_sheet_by_yearly_em_df)
```

**标签**: by, 股票, stock, sheet, profit, 股票数据, yearly, em

---

#### ak.stock_profit_sheet_by_quarterly_em

- **描述**: 东方财富-股票-财务分析-利润表-按单季度
- **数据源**: https://emweb.securities.eastmoney.com/PC_HSF10/NewFinanceAnalysis/Index?type=web&code=sh600519#lrb-0
- **使用限制**: 单次获取指定 symbol 的利润表-按单季度数据

**输入参数**:
- `symbol` (str)*: symbol="SH600519"; 股票代码

**输出字段**:
- `-` (-): 204 项，不逐一列出

**示例代码**:
```python
import akshare as ak

stock_profit_sheet_by_quarterly_em_df = ak.stock_profit_sheet_by_quarterly_em(symbol="SH600519")
print(stock_profit_sheet_by_quarterly_em_df)
```

**标签**: by, 股票, stock, sheet, profit, 股票数据, quarterly, em

---

#### ak.stock_cash_flow_sheet_by_report_em

- **描述**: 东方财富-股票-财务分析-现金流量表-按报告期
- **数据源**: https://emweb.securities.eastmoney.com/PC_HSF10/NewFinanceAnalysis/Index?type=web&code=sh600519#lrb-0
- **使用限制**: 单次获取指定 symbol 的现金流量表-按报告期数据

**输入参数**:
- `symbol` (str)*: symbol="SH600519"; 股票代码

**输出字段**:
- `-` (-): 252 项，不逐一列出

**示例代码**:
```python
import akshare as ak

stock_cash_flow_sheet_by_report_em_df = ak.stock_cash_flow_sheet_by_report_em(symbol="SH600519")
print(stock_cash_flow_sheet_by_report_em_df)
```

**标签**: report, by, 股票, stock, sheet, cash, 股票数据, em, flow

---

#### ak.stock_cash_flow_sheet_by_yearly_em

- **描述**: 东方财富-股票-财务分析-现金流量表-按年度
- **数据源**: https://emweb.securities.eastmoney.com/PC_HSF10/NewFinanceAnalysis/Index?type=web&code=sh600519#lrb-0
- **使用限制**: 单次获取指定 symbol 的现金流量表-按年度数据

**输入参数**:
- `symbol` (str)*: symbol="SH600519"; 股票代码

**输出字段**:
- `-` (-): 314 项，不逐一列出

**示例代码**:
```python
import akshare as ak

stock_cash_flow_sheet_by_yearly_em_df = ak.stock_cash_flow_sheet_by_yearly_em(symbol="SH600519")
print(stock_cash_flow_sheet_by_yearly_em_df)
```

**标签**: by, 股票, stock, sheet, cash, 股票数据, yearly, em, flow

---

#### ak.stock_cash_flow_sheet_by_quarterly_em

- **描述**: 东方财富-股票-财务分析-现金流量表-按单季度
- **数据源**: https://emweb.securities.eastmoney.com/PC_HSF10/NewFinanceAnalysis/Index?type=web&code=sh600519#lrb-0
- **使用限制**: 单次获取指定 symbol 的现金流量表-按单季度数据

**输入参数**:
- `symbol` (str)*: symbol="SH600519"; 股票代码

**输出字段**:
- `-` (-): 315 项，不逐一列出

**示例代码**:
```python
import akshare as ak

stock_cash_flow_sheet_by_quarterly_em_df = ak.stock_cash_flow_sheet_by_quarterly_em(symbol="SH600519")
print(stock_cash_flow_sheet_by_quarterly_em_df)
```

**标签**: by, 股票, stock, sheet, cash, 股票数据, quarterly, em, flow

---

#### ak.stock_financial_debt_ths

- **描述**: 同花顺-财务指标-资产负债表
- **数据源**: https://basic.10jqka.com.cn/new/000063/finance.html
- **使用限制**: 单次获取资产负债表所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="000063"; 股票代码
- `indicator` (str)*: indicator="按报告期"; choice of {"按报告期", "按年度", "按单季度"}

**输出字段**:
- `-` (-): 80 项，不逐一列出

**示例代码**:
```python
import akshare as ak

stock_financial_debt_ths_df = ak.stock_financial_debt_ths(symbol="000063", indicator="按年度")
print(stock_financial_debt_ths_df)
```

**标签**: ths, financial, stock, debt, 股票数据

---

#### ak.stock_financial_benefit_ths

- **描述**: 同花顺-财务指标-利润表
- **数据源**: https://basic.10jqka.com.cn/new/000063/finance.html
- **使用限制**: 单次获取利润表所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="000063"; 股票代码
- `indicator` (str)*: indicator="按报告期"; choice of {"按报告期", "按年度", "按单季度"}

**输出字段**:
- `-` (-): 45 项，不逐一列出

**示例代码**:
```python
import akshare as ak

stock_financial_benefit_ths_df = ak.stock_financial_benefit_ths(symbol="000063", indicator="按报告期")
print(stock_financial_benefit_ths_df)
```

**标签**: ths, financial, stock, 股票数据, benefit

---

#### ak.stock_financial_cash_ths

- **描述**: 同花顺-财务指标-现金流量表
- **数据源**: https://basic.10jqka.com.cn/new/000063/finance.html
- **使用限制**: 单次获取现金流量表所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="000063"; 股票代码
- `indicator` (str)*: indicator="按报告期"; choice of {"按报告期", "按年度", "按单季度"}

**输出字段**:
- `-` (-): 75 项，不逐一列出

**示例代码**:
```python
import akshare as ak

stock_financial_cash_ths_df = ak.stock_financial_cash_ths(symbol="000063", indicator="按单季度")
print(stock_financial_cash_ths_df)
```

**标签**: ths, financial, stock, cash, 股票数据

---

#### ak.stock_balance_sheet_by_report_delisted_em

- **描述**: 东方财富-股票-财务分析-资产负债表-已退市股票-按报告期
- **数据源**: https://emweb.securities.eastmoney.com/pc_hsf10/pages/index.html?type=web&code=SZ000013#/cwfx/zcfzb
- **使用限制**: 单次获取指定 symbol 的资产负债表-按报告期数据

**输入参数**:
- `symbol` (str)*: symbol="SZ000013"; 带市场标识的已退市股票代码

**输出字段**:
- `-` (-): 319项，不逐一列出

**示例代码**:
```python
import akshare as ak

stock_balance_sheet_by_report_delisted_em_df = ak.stock_balance_sheet_by_report_delisted_em(symbol="SZ000013")
print(stock_balance_sheet_by_report_delisted_em_df)
```

**标签**: report, by, 股票, stock, balance, sheet, delisted, 股票数据, em

---

#### ak.stock_profit_sheet_by_report_delisted_em

- **描述**: 东方财富-股票-财务分析-利润表-已退市股票-按报告期
- **数据源**: https://emweb.securities.eastmoney.com/pc_hsf10/pages/index.html?type=web&code=SZ000013#/cwfx/lrb
- **使用限制**: 单次获取指定 symbol 的利润表-按报告期数据

**输入参数**:
- `symbol` (str)*: symbol="SZ000013"; 带市场标识的已退市股票代码

**输出字段**:
- `-` (-): 203 项，不逐一列出

**示例代码**:
```python
import akshare as ak

stock_profit_sheet_by_report_delisted_em_df = ak.stock_profit_sheet_by_report_delisted_em(symbol="SZ000013")
print(stock_profit_sheet_by_report_delisted_em_df)
```

**标签**: report, by, 股票, stock, sheet, delisted, profit, 股票数据, em

---

#### ak.stock_cash_flow_sheet_by_report_delisted_em

- **描述**: 东方财富-股票-财务分析-现金流量表-已退市股票-按报告期
- **数据源**: https://emweb.securities.eastmoney.com/pc_hsf10/pages/index.html?type=web&code=SZ000013#/cwfx/xjllb
- **使用限制**: 单次获取指定 symbol 的现金流量表-按报告期数据

**输入参数**:
- `symbol` (str)*: symbol="SZ000013"; 带市场标识的已退市股票代码

**输出字段**:
- `-` (-): 252 项，不逐一列出

**示例代码**:
```python
import akshare as ak

stock_cash_flow_sheet_by_report_delisted_em_df = ak.stock_cash_flow_sheet_by_report_delisted_em(symbol="SZ000013")
print(stock_cash_flow_sheet_by_report_delisted_em_df)
```

**标签**: report, by, 股票, stock, sheet, delisted, cash, 股票数据, em, flow

---

#### ak.stock_financial_hk_report_em

- **描述**: 东方财富-港股-财务报表-三大报表
- **数据源**: https://emweb.securities.eastmoney.com/PC_HKF10/FinancialAnalysis/index?type=web&code=00700
- **使用限制**: 单次获取指定股票、指定报告且指定报告期的数据

**输入参数**:
- `stock` (str)*: stock="00700"; 股票代码
- `symbol` (str)*: symbol="现金流量表"; choice of {"资产负债表", "利润表", "现金流量表"}
- `indicator` (str)*: indicator="年度"; choice of {"年度", "报告期"}

**输出字段**:
- `SECUCODE` (object): -
- `SECURITY_CODE` (object): -
- `SECURITY_NAME_ABBR` (object): -
- `ORG_CODE` (object): -
- `REPORT_DATE` (object): -
- `DATE_TYPE_CODE` (object): -
- `FISCAL_YEAR` (object): -
- `STD_ITEM_CODE` (object): -
- `STD_ITEM_NAME` (object): -
- `AMOUNT` (float64): -
- `STD_REPORT_DATE` (object): -

**示例代码**:
```python
import akshare as ak

stock_financial_hk_report_em_df = ak.stock_financial_hk_report_em(stock="00700", symbol="资产负债表", indicator="年度")
print(stock_financial_hk_report_em_df)
```

**标签**: report, financial, stock, hk, 股票数据, em

---

#### ak.stock_financial_us_report_em

- **描述**: 东方财富-美股-财务分析-三大报表
- **数据源**: https://emweb.eastmoney.com/PC_USF10/pages/index.html?code=TSLA&type=web&color=w#/cwfx/zyzb
- **使用限制**: 单次获取指定股票、指定报告且指定报告期的数据

**输入参数**:
- `stock` (str)*: stock="TSLA"; 股票代码
- `symbol` (str)*: symbol="资产负债表"; choice of {"资产负债表", "综合损益表", "现金流量表"}
- `indicator` (str)*: indicator="年报"; choice of {"年报", "单季报", "累计季报"}

**输出字段**:
- `SECUCODE` (object): -
- `SECURITY_CODE` (object): -
- `SECURITY_NAME_ABBR` (object): -
- `REPORT_DATE` (object): -
- `REPORT_TYPE` (object): -
- `REPORT` (object): -
- `STD_ITEM_CODE` (object): -
- `AMOUNT` (float64): -
- `ITEM_NAME` (object): -

**示例代码**:
```python
import akshare as ak

stock_financial_us_report_em_df = ak.stock_financial_us_report_em(stock="TSLA", symbol="资产负债表", indicator="年报")
print(stock_financial_us_report_em_df)
```

**标签**: report, financial, stock, us, 股票数据, em

---

#### ak.stock_financial_abstract

- **描述**: 新浪财经-财务报表-关键指标
- **数据源**: https://vip.stock.finance.sina.com.cn/corp/go.php/vFD_FinanceSummary/stockid/600004.phtml
- **使用限制**: 单次获取关键指标所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="600004"; 股票代码

**输出字段**:
- `选项` (object): -
- `指标` (object): -
- `【具体的报告期】` (object): -

**示例代码**:
```python
import akshare as ak

stock_financial_abstract_df = ak.stock_financial_abstract(symbol="600004")
print(stock_financial_abstract_df)
```

**标签**: stock, abstract, financial, 股票数据

---

#### ak.stock_financial_abstract_ths

- **描述**: 同花顺-财务指标-主要指标
- **数据源**: https://basic.10jqka.com.cn/new/000063/finance.html
- **使用限制**: 单次获取指定 symbol 的所有数据

**输入参数**:
- `symbol` (str)*: symbol="000063"; 股票代码
- `indicator` (str)*: indicator="按报告期"; choice of {"按报告期", "按年度", "按单季度"}

**输出字段**:
- `报告期` (object): -
- `净利润` (object): -
- `净利润同比增长率` (object): -
- `扣非净利润` (object): -
- `扣非净利润同比增长率` (object): -
- `营业总收入` (object): -
- `营业总收入同比增长率` (object): -
- `基本每股收益` (object): -
- `每股净资产` (object): -
- `每股资本公积金` (object): -
- `每股未分配利润` (object): -
- `每股经营现金流` (object): -
- `销售净利率` (object): -
- `销售毛利率` (object): -
- `净资产收益率` (object): -
- `净资产收益率-摊薄` (object): -
- `营业周期` (object): -
- `存货周转率` (object): -
- `存货周转天数` (object): -
- `应收账款周转天数` (object): -
- `流动比率` (object): -
- `速动比率` (object): -
- `保守速动比率` (object): -
- `产权比率` (object): -
- `资产负债率` (object): -

**示例代码**:
```python
import akshare as ak

stock_financial_abstract_ths_df = ak.stock_financial_abstract_ths(symbol="000063", indicator="按报告期")
print(stock_financial_abstract_ths_df)
```

**标签**: ths, financial, stock, abstract, 股票数据

---

#### ak.stock_financial_analysis_indicator_em

- **描述**: 东方财富-A股-财务分析-主要指标
- **数据源**: https://emweb.securities.eastmoney.com/PC_HKF10/pages/home/index.html?code=00700&type=web&color=w#/newfinancialanalysis
- **使用限制**: 单次获取指定 symbol 的所有数据

**输入参数**:
- `symbol` (str)*: symbol="301389.SZ"; 股票代码
- `indicator` (str)*: indicator="按报告期"; choice of {"按报告期", "按单季度"}

**输出字段**:
- `-` (不逐一列出): -

**示例代码**:
```python
import akshare as ak

stock_financial_analysis_indicator_em_df = ak.stock_financial_analysis_indicator_em(symbol="301389.SZ", indicator="按报告期")
print(stock_financial_analysis_indicator_em_df)
```

**标签**: indicator, financial, stock, A股, analysis, 股票数据, em

---

#### ak.stock_financial_analysis_indicator

- **描述**: 新浪财经-财务分析-财务指标
- **数据源**: https://money.finance.sina.com.cn/corp/go.php/vFD_FinancialGuideLine/stockid/600004/ctrl/2019/displaytype/4.phtml
- **使用限制**: 单次获取指定 symbol 和 start_year 的所有财务指标历史数据

**输入参数**:
- `symbol` (str)*: symbol="600004"; 股票代码
- `start_year` (str)*: start_year="2020"; 开始查询的时间

**输出字段**:
- `日期` (object): -
- `摊薄每股收益(元)` (float64): -
- `加权每股收益(元)` (float64): -
- `每股收益_调整后(元)` (float64): -
- `扣除非经常性损益后的每股收益(元)` (float64): -
- `每股净资产_调整前(元)` (float64): -
- `每股净资产_调整后(元)` (float64): -
- `每股经营性现金流(元)` (float64): -
- `每股资本公积金(元)` (float64): -
- `每股未分配利润(元)` (float64): -
- `调整后的每股净资产(元)` (float64): -
- `总资产利润率(%)` (float64): -
- `主营业务利润率(%)` (float64): -
- `总资产净利润率(%)` (float64): -
- `成本费用利润率(%)` (float64): -
- `营业利润率(%)` (float64): -
- `主营业务成本率(%)` (float64): -
- `销售净利率(%)` (float64): -
- `股本报酬率(%)` (float64): -
- `净资产报酬率(%)` (float64): -
- `资产报酬率(%)` (float64): -
- `销售毛利率(%)` (float64): -
- `三项费用比重` (float64): -
- `非主营比重` (float64): -
- `主营利润比重` (float64): -
- `股息发放率(%)` (float64): -
- `投资收益率(%)` (float64): -
- `主营业务利润(元)` (float64): -
- `净资产收益率(%)` (float64): -
- `加权净资产收益率(%)` (float64): -
- `扣除非经常性损益后的净利润(元)` (float64): -
- `主营业务收入增长率(%)` (float64): -
- `净利润增长率(%)` (float64): -
- `净资产增长率(%)` (float64): -
- `总资产增长率(%)` (float64): -
- `应收账款周转率(次)` (float64): -
- `应收账款周转天数(天)` (float64): -
- `存货周转天数(天)` (float64): -
- `存货周转率(次)` (float64): -
- `固定资产周转率(次)` (float64): -
- `总资产周转率(次)` (float64): -
- `总资产周转天数(天)` (float64): -
- `流动资产周转率(次)` (float64): -
- `流动资产周转天数(天)` (float64): -
- `股东权益周转率(次)` (float64): -
- `流动比率` (float64): -
- `速动比率` (float64): -
- `现金比率(%)` (float64): -
- `利息支付倍数` (float64): -
- `长期债务与营运资金比率(%)` (float64): -
- `股东权益比率(%)` (float64): -
- `长期负债比率(%)` (float64): -
- `股东权益与固定资产比率(%)` (float64): -
- `负债与所有者权益比率(%)` (float64): -
- `长期资产与长期资金比率(%)` (float64): -
- `资本化比率(%)` (float64): -
- `固定资产净值率(%)` (float64): -
- `资本固定化比率(%)` (float64): -
- `产权比率(%)` (float64): -
- `清算价值比率(%)` (float64): -
- `固定资产比重(%)` (float64): -
- `资产负债率(%)` (float64): -
- `总资产(元)` (float64): -
- `经营现金净流量对销售收入比率(%)` (float64): -
- `资产的经营现金流量回报率(%)` (float64): -
- `经营现金净流量与净利润的比率(%)` (float64): -
- `经营现金净流量对负债比率(%)` (float64): -
- `现金流量比率(%)` (float64): -
- `短期股票投资(元)` (float64): -
- `短期债券投资(元)` (float64): -
- `短期其它经营性投资(元)` (float64): -
- `长期股票投资(元)` (float64): -
- `长期债券投资(元)` (float64): -
- `长期其它经营性投资(元)` (float64): -
- `1年以内应收帐款(元)` (float64): -
- `1-2年以内应收帐款(元)` (float64): -
- `2-3年以内应收帐款(元)` (float64): -
- `3年以内应收帐款(元)` (float64): -
- `1年以内预付货款(元)` (float64): -
- `1-2年以内预付货款(元)` (float64): -
- `2-3年以内预付货款(元)` (float64): -
- `3年以内预付货款(元)` (float64): -
- `1年以内其它应收款(元)` (float64): -
- `1-2年以内其它应收款(元)` (float64): -
- `2-3年以内其它应收款(元)` (float64): -
- `3年以内其它应收款(元)` (float64): -

**示例代码**:
```python
import akshare as ak

stock_financial_analysis_indicator_df = ak.stock_financial_analysis_indicator(symbol="600004", start_year="2020")
print(stock_financial_analysis_indicator_df)
```

**标签**: indicator, financial, stock, analysis, 股票数据

---

#### ak.stock_financial_hk_analysis_indicator_em

- **描述**: 东方财富-港股-财务分析-主要指标
- **数据源**: https://emweb.securities.eastmoney.com/PC_HKF10/NewFinancialAnalysis/index?type=web&code=00700
- **使用限制**: 单次获取财务指标所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="00700"; 股票代码
- `indicator` (str)*: indicator="年度"; choice of {"年度", "报告期"}

**输出字段**:
- `SECUCODE` (object): -
- `SECURITY_CODE` (object): -
- `SECURITY_NAME_ABBR` (object): -
- `ORG_CODE` (object): -
- `REPORT_DATE` (object): -
- `DATE_TYPE_CODE` (object): -
- `PER_NETCASH_OPERATE` (float64): -
- `PER_OI` (float64): -
- `BPS` (float64): -
- `BASIC_EPS` (float64): -
- `DILUTED_EPS` (float64): -
- `OPERATE_INCOME` (int64): -
- `OPERATE_INCOME_YOY` (float64): -
- `GROSS_PROFIT` (int64): -
- `GROSS_PROFIT_YOY` (float64): -
- `HOLDER_PROFIT` (int64): -
- `HOLDER_PROFIT_YOY` (float64): -
- `GROSS_PROFIT_RATIO` (float64): -
- `EPS_TTM` (float64): -
- `OPERATE_INCOME_QOQ` (float64): -
- `NET_PROFIT_RATIO` (float64): -
- `ROE_AVG` (float64): -
- `GROSS_PROFIT_QOQ` (float64): -
- `ROA` (float64): -
- `HOLDER_PROFIT_QOQ` (float64): -
- `ROE_YEARLY` (float64): -
- `ROIC_YEARLY` (float64): -
- `TAX_EBT` (float64): -
- `OCF_SALES` (float64): -
- `DEBT_ASSET_RATIO` (float64): -
- `CURRENT_RATIO` (float64): -
- `CURRENTDEBT_DEBT` (float64): -
- `START_DATE` (object): -
- `FISCAL_YEAR` (object): -
- `CURRENCY` (object): -
- `IS_CNY_CODE` (int64): -

**示例代码**:
```python
import akshare as ak

stock_financial_hk_analysis_indicator_em_df = ak.stock_financial_hk_analysis_indicator_em(symbol="00700", indicator="年度")
print(stock_financial_hk_analysis_indicator_em_df)
```

**标签**: indicator, financial, stock, hk, analysis, 股票数据, em

---

#### ak.stock_financial_us_analysis_indicator_em

- **描述**: 东方财富-美股-财务分析-主要指标
- **数据源**: https://emweb.eastmoney.com/PC_USF10/pages/index.html?code=TSLA&type=web&color=w#/cwfx/zyzb
- **使用限制**: 单次获取指定股票的所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="TSLA"; 股票代码
- `indicator` (str)*: indicator="年报"; choice of {"年报", "单季报", "累计季报"}

**输出字段**:
- `SECUCODE` (object): -
- `SECURITY_CODE` (object): -
- `SECURITY_NAME_ABBR` (object): -
- `ORG_CODE` (object): -
- `SECURITY_INNER_CODE` (object): -
- `ACCOUNTING_STANDARDS` (object): -
- `NOTICE_DATE` (object): -
- `START_DATE` (object): -
- `REPORT_DATE` (object): -
- `FINANCIAL_DATE` (object): -
- `STD_REPORT_DATE` (object): -
- `CURRENCY` (object): -
- `DATE_TYPE` (object): -
- `DATE_TYPE_CODE` (object): -
- `REPORT_TYPE` (object): -
- `REPORT_DATA_TYPE` (object): -
- `ORGTYPE` (object): -
- `OPERATE_INCOME` (float64): -
- `OPERATE_INCOME_YOY` (float64): -
- `GROSS_PROFIT` (float64): -
- `GROSS_PROFIT_YOY` (float64): -
- `PARENT_HOLDER_NETPROFIT` (int64): -
- `PARENT_HOLDER_NETPROFIT_YOY` (float64): -
- `BASIC_EPS` (float64): -
- `DILUTED_EPS` (float64): -
- `GROSS_PROFIT_RATIO` (float64): -
- `NET_PROFIT_RATIO` (float64): -
- `ACCOUNTS_RECE_TR` (float64): -
- `INVENTORY_TR` (float64): -
- `TOTAL_ASSETS_TR` (float64): -
- `ACCOUNTS_RECE_TDAYS` (float64): -
- `INVENTORY_TDAYS` (float64): -
- `TOTAL_ASSETS_TDAYS` (float64): -
- `ROE_AVG` (float64): -
- `ROA` (float64): -
- `CURRENT_RATIO` (float64): -
- `SPEED_RATIO` (float64): -
- `OCF_LIQDEBT` (float64): -
- `DEBT_ASSET_RATIO` (float64): -
- `EQUITY_RATIO` (float64): -
- `BASIC_EPS_YOY` (float64): -
- `GROSS_PROFIT_RATIO_YOY` (float64): -
- `NET_PROFIT_RATIO_YOY` (float64): -
- `ROE_AVG_YOY` (float64): -
- `ROA_YOY` (float64): -
- `DEBT_ASSET_RATIO_YOY` (float64): -
- `CURRENT_RATIO_YOY` (float64): -
- `SPEED_RATIO_YOY` (float64): -

**示例代码**:
```python
import akshare as ak

stock_financial_us_analysis_indicator_em_df = ak.stock_financial_us_analysis_indicator_em(symbol="TSLA", indicator="年报")
print(stock_financial_us_analysis_indicator_em_df)
```

**标签**: indicator, financial, stock, analysis, us, 股票数据, em

---

#### ak.stock_history_dividend

- **描述**: 新浪财经-发行与分配-历史分红
- **数据源**: http://vip.stock.finance.sina.com.cn/q/go.php/vInvestConsult/kind/lsfh/index.phtml
- **使用限制**: 单次获取所有股票的历史分红数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `代码` (object): -
- `名称` (object): -
- `上市日期` (object): -
- `累计股息` (float64): 注意单位: %
- `年均股息` (float64): 注意单位: %
- `分红次数` (float64): -
- `融资总额` (float64): 注意单位: 亿
- `融资次数` (float64): -

**示例代码**:
```python
import akshare as ak

stock_history_dividend_df = ak.stock_history_dividend()
print(stock_history_dividend_df)
```

**标签**: stock, 历史, 股票数据, dividend, history

---

#### ak.stock_gdfx_free_top_10_em

- **描述**: 东方财富网-个股-十大流通股东
- **数据源**: https://emweb.securities.eastmoney.com/PC_HSF10/ShareholderResearch/Index?type=web&code=SH688686#sdltgd-0
- **使用限制**: 单次返回指定 symbol 和 date 的所有数据

**输入参数**:
- `symbol` (str)*: symbol="sh688686"; 带市场标识的股票代码
- `date` (str)*: date="20240930"; 财报发布季度最后日

**输出字段**:
- `名次` (int64): -
- `股东名称` (object): -
- `股东性质` (object): -
- `股份类型` (object): -
- `持股数` (int64): 注意单位: 股
- `占总流通股本持股比例` (float64): 注意单位: %
- `增减` (object): 注意单位: 股
- `变动比率` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_gdfx_free_top_10_em_df = ak.stock_gdfx_free_top_10_em(symbol="sh688686", date="20240930")
print(stock_gdfx_free_top_10_em_df)
```

**标签**: stock, gdfx, 股票数据, free, 10, top, em

---

#### ak.stock_gdfx_top_10_em

- **描述**: 东方财富网-个股-十大股东
- **数据源**: https://emweb.securities.eastmoney.com/PC_HSF10/ShareholderResearch/Index?type=web&code=SH688686#sdltgd-0
- **使用限制**: 单次返回指定 symbol 和 date 的所有数据

**输入参数**:
- `symbol` (str)*: symbol="sh688686"; 带市场标识的股票代码
- `date` (str)*: date="20210630"; 财报发布季度最后日

**输出字段**:
- `名次` (int64): -
- `股东名称` (object): -
- `股份类型` (object): -
- `持股数` (int64): 注意单位: 股
- `占总股本持股比例` (float64): 注意单位: %
- `增减` (object): 注意单位: 股
- `变动比率` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_gdfx_top_10_em_df = ak.stock_gdfx_top_10_em(symbol="sh688686", date="20210630")
print(stock_gdfx_top_10_em_df)
```

**标签**: stock, gdfx, 股票数据, 10, top, em

---

#### ak.stock_gdfx_free_holding_change_em

- **描述**: 东方财富网-数据中心-股东分析-股东持股变动统计-十大流通股东
- **数据源**: https://data.eastmoney.com/gdfx/HoldingAnalyse.html
- **使用限制**: 单次返回指定 date 的所有数据

**输入参数**:
- `date` (str)*: date="20210930"; 财报发布季度最后日

**输出字段**:
- `序号` (int64): -
- `股东名称` (object): -
- `股东类型` (object): -
- `期末持股只数统计-总持有` (float64): -
- `期末持股只数统计-新进` (float64): -
- `期末持股只数统计-增加` (float64): -
- `期末持股只数统计-不变` (float64): -
- `期末持股只数统计-减少` (float64): -
- `流通市值统计` (float64): 注意单位: 元
- `持有个股` (object): -

**示例代码**:
```python
import akshare as ak

stock_gdfx_free_holding_change_em_df = ak.stock_gdfx_free_holding_change_em(date="20210930")
print(stock_gdfx_free_holding_change_em_df)
```

**标签**: stock, holding, change, gdfx, 股票数据, free, em

---

#### ak.stock_gdfx_holding_change_em

- **描述**: 东方财富网-数据中心-股东分析-股东持股变动统计-十大股东
- **数据源**: https://data.eastmoney.com/gdfx/HoldingAnalyse.html
- **使用限制**: 单次返回指定 date 的所有数据

**输入参数**:
- `date` (str)*: date="20210930"; 财报发布季度最后日

**输出字段**:
- `序号` (int64): -
- `股东名称` (object): -
- `股东类型` (object): -
- `期末持股只数统计-总持有` (float64): -
- `期末持股只数统计-新进` (float64): -
- `期末持股只数统计-增加` (float64): -
- `期末持股只数统计-不变` (float64): -
- `期末持股只数统计-减少` (float64): -
- `流通市值统计` (float64): 注意单位: 元
- `持有个股` (object): -

**示例代码**:
```python
import akshare as ak

stock_gdfx_holding_change_em_df = ak.stock_gdfx_holding_change_em(date="20210930")
print(stock_gdfx_holding_change_em_df)
```

**标签**: stock, holding, change, gdfx, 股票数据, em

---

#### ak.stock_management_change_ths

- **描述**: 同花顺-公司大事-高管持股变动
- **数据源**: https://basic.10jqka.com.cn/new/688981/event.html
- **使用限制**: 单次返回所有数据

**输入参数**:
- `symbol` (str)*: symbol="688981"; 股票代码

**输出字段**:
- `公告日期` (object): -
- `变动人` (object): -
- `与公司高管关系` (object): -
- `变动数量` (object): 注意单位: 股
- `交易均价` (object): 注意单位: 元
- `剩余股数` (object): 注意单位: 股
- `变动途径` (object): -

**示例代码**:
```python
import akshare as ak

stock_management_change_ths_df = ak.stock_management_change_ths(symbol="688981")
print(stock_management_change_ths_df)
```

**标签**: ths, stock, management, change, 股票数据

---

#### ak.stock_shareholder_change_ths

- **描述**: 同花顺-公司大事-股东持股变动
- **数据源**: https://basic.10jqka.com.cn/new/688981/event.html
- **使用限制**: 单次返回所有数据

**输入参数**:
- `symbol` (str)*: symbol="688981"; 股票代码

**输出字段**:
- `公告日期` (object): -
- `变动股东` (object): -
- `变动数量` (object): 注意单位: 股
- `交易均价` (object): 注意单位: 元
- `剩余股份总数` (object): 注意单位: 股
- `变动期间` (object): -
- `变动途径` (object): -

**示例代码**:
```python
import akshare as ak

stock_shareholder_change_ths_df = ak.stock_shareholder_change_ths(symbol="688981")
print(stock_shareholder_change_ths_df)
```

**标签**: ths, stock, change, 股票数据, shareholder

---

#### ak.stock_gdfx_free_holding_analyse_em

- **描述**: 东方财富网-数据中心-股东分析-股东持股分析-十大流通股东
- **数据源**: https://data.eastmoney.com/gdfx/HoldingAnalyse.html
- **使用限制**: 单次获取返回所有数据

**输入参数**:
- `date` (str)*: date="20230930"; 财报发布季度最后日

**输出字段**:
- `序号` (int64): -
- `股东名称` (object): -
- `股东类型` (object): -
- `股票代码` (object): -
- `股票简称` (object): -
- `报告期` (object): -
- `期末持股-数量` (float64): 注意单位: 股
- `期末持股-数量变化` (float64): 注意单位: 股
- `期末持股-数量变化比例` (float64): 注意单位: %
- `期末持股-持股变动` (float64): -
- `期末持股-流通市值` (float64): 注意单位: 元
- `公告日` (object): -
- `公告日后涨跌幅-10个交易日` (float64): 注意单位: %
- `公告日后涨跌幅-30个交易日` (float64): 注意单位: %
- `公告日后涨跌幅-60个交易日` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_gdfx_free_holding_analyse_em_df = ak.stock_gdfx_free_holding_analyse_em(date="20230930")
print(stock_gdfx_free_holding_analyse_em_df)
```

**标签**: stock, holding, analyse, gdfx, 股票数据, free, em

---

#### ak.stock_gdfx_holding_analyse_em

- **描述**: 东方财富网-数据中心-股东分析-股东持股分析-十大股东
- **数据源**: https://data.eastmoney.com/gdfx/HoldingAnalyse.html
- **使用限制**: 单次获取返回所有数据

**输入参数**:
- `date` (str)*: date="20210930"; 财报发布季度最后日

**输出字段**:
- `序号` (int64): -
- `股东名称` (object): -
- `股东类型` (object): -
- `股票代码` (object): -
- `股票简称` (object): -
- `报告期` (object): -
- `期末持股-数量` (float64): 注意单位: 股
- `期末持股-数量变化` (float64): 注意单位: 股
- `期末持股-数量变化比例` (float64): 注意单位: %
- `期末持股-持股变动` (float64): -
- `期末持股-流通市值` (float64): 注意单位: 元
- `公告日` (object): -
- `公告日后涨跌幅-10个交易日` (float64): 注意单位: %
- `公告日后涨跌幅-30个交易日` (float64): 注意单位: %
- `公告日后涨跌幅-60个交易日` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_gdfx_holding_analyse_em_df = ak.stock_gdfx_holding_analyse_em(date="20210930")
print(stock_gdfx_holding_analyse_em_df)
```

**标签**: stock, holding, analyse, gdfx, 股票数据, em

---

#### ak.stock_gdfx_free_holding_detail_em

- **描述**: 东方财富网-数据中心-股东分析-股东持股明细-十大流通股东
- **数据源**: https://data.eastmoney.com/gdfx/HoldingAnalyse.html
- **使用限制**: 单次返回指定 date 的所有数据

**输入参数**:
- `date` (str)*: date="20210930"; 财报发布季度最后日

**输出字段**:
- `序号` (int64): -
- `股东名称` (object): -
- `股东类型` (object): -
- `股票代码` (object): -
- `股票简称` (object): -
- `报告期` (object): -
- `期末持股-数量` (float64): 注意单位: 股
- `期末持股-数量变化` (float64): 注意单位: 股
- `期末持股-数量变化比例` (float64): 注意单位: %
- `期末持股-持股变动` (float64): -
- `期末持股-流通市值` (float64): 注意单位: 元
- `公告日` (object): -

**示例代码**:
```python
import akshare as ak

stock_gdfx_free_holding_detail_em_df = ak.stock_gdfx_free_holding_detail_em(date="20210930")
print(stock_gdfx_free_holding_detail_em_df)
```

**标签**: em, stock, holding, gdfx, 股票数据, free, detail

---

#### ak.stock_gdfx_holding_detail_em

- **描述**: 东方财富网-数据中心-股东分析-股东持股明细-十大股东
- **数据源**: https://data.eastmoney.com/gdfx/HoldingAnalyse.html
- **使用限制**: 单次返回指定参数的所有数据

**输入参数**:
- `date` (str)*: date="20230331"; 财报发布季度最后日
- `indicator` (str)*: indicator="个人"; 股东类型; choice of {"个人", "基金", "QFII", "社保", "券商", "信托"}
- `symbol` (str)*: symbol="新进"; 持股变动; choice of {"新进", "增加", "不变", "减少"}

**输出字段**:
- `序号` (int64): -
- `股东名称` (object): -
- `股东排名` (object): -
- `股票代码` (object): -
- `股票简称` (object): -
- `报告期` (object): -
- `期末持股-数量` (float64): 注意单位: 股
- `期末持股-数量变化` (float64): 注意单位: 股
- `期末持股-数量变化比例` (float64): 注意单位: %
- `期末持股-持股变动` (float64): -
- `期末持股-流通市值` (float64): 注意单位: 元
- `公告日` (object): -
- `股东类型` (object): -

**示例代码**:
```python
import akshare as ak

stock_gdfx_holding_detail_em_df = ak.stock_gdfx_holding_detail_em(date="20230331", indicator="个人", symbol="新进")
print(stock_gdfx_holding_detail_em_df)
```

**标签**: em, stock, holding, gdfx, 股票数据, detail

---

#### ak.stock_gdfx_free_holding_statistics_em

- **描述**: 东方财富网-数据中心-股东分析-股东持股统计-十大股东
- **数据源**: https://data.eastmoney.com/gdfx/HoldingAnalyse.html
- **使用限制**: 单次返回指定 date 的所有数据

**输入参数**:
- `date` (str)*: date="20210930"; 财报发布季度最后日

**输出字段**:
- `序号` (int64): -
- `股东名称` (object): -
- `股东类型` (object): -
- `统计次数` (int64): -
- `公告日后涨幅统计-10个交易日-平均涨幅` (float64): -
- `公告日后涨幅统计-10个交易日-最大涨幅` (float64): -
- `公告日后涨幅统计-10个交易日-最小涨幅` (float64): -
- `公告日后涨幅统计-30个交易日-平均涨幅` (float64): -
- `公告日后涨幅统计-30个交易日-最大涨幅` (float64): -
- `公告日后涨幅统计-30个交易日-最小涨幅` (float64): -
- `公告日后涨幅统计-60个交易日-平均涨幅` (float64): -
- `公告日后涨幅统计-60个交易日-最大涨幅` (float64): -
- `公告日后涨幅统计-60个交易日-最小涨幅` (float64): -
- `持有个股` (object): -

**示例代码**:
```python
import akshare as ak

stock_gdfx_free_holding_statistics_em_df = ak.stock_gdfx_free_holding_statistics_em(date="20210930")
print(stock_gdfx_free_holding_statistics_em_df)
```

**标签**: stock, holding, gdfx, 股票数据, free, statistics, em

---

#### ak.stock_gdfx_holding_statistics_em

- **描述**: 东方财富网-数据中心-股东分析-股东持股统计-十大股东
- **数据源**: https://data.eastmoney.com/gdfx/HoldingAnalyse.html
- **使用限制**: 单次返回指定 date 的所有数据

**输入参数**:
- `date` (str)*: date="20210930"; 财报发布季度最后日

**输出字段**:
- `序号` (int64): -
- `股东名称` (object): -
- `股东类型` (object): -
- `统计次数` (int64): -
- `公告日后涨幅统计-10个交易日-平均涨幅` (float64): -
- `公告日后涨幅统计-10个交易日-最大涨幅` (float64): -
- `公告日后涨幅统计-10个交易日-最小涨幅` (float64): -
- `公告日后涨幅统计-30个交易日-平均涨幅` (float64): -
- `公告日后涨幅统计-30个交易日-最大涨幅` (float64): -
- `公告日后涨幅统计-30个交易日-最小涨幅` (float64): -
- `公告日后涨幅统计-60个交易日-平均涨幅` (float64): -
- `公告日后涨幅统计-60个交易日-最大涨幅` (float64): -
- `公告日后涨幅统计-60个交易日-最小涨幅` (float64): -
- `持有个股` (object): -

**示例代码**:
```python
import akshare as ak

stock_gdfx_holding_statistics_em_df = ak.stock_gdfx_holding_statistics_em(date="20210930")
print(stock_gdfx_holding_statistics_em_df)
```

**标签**: stock, holding, gdfx, 股票数据, statistics, em

---

#### ak.stock_gdfx_free_holding_teamwork_em

- **描述**: 东方财富网-数据中心-股东分析-股东协同-十大流通股东
- **数据源**: https://data.eastmoney.com/gdfx/HoldingAnalyse.html
- **使用限制**: 单次返回所有数据

**输入参数**:
- `symbol` (str)*: symbol="社保"; choice of {"全部", "个人", "基金", "QFII", "社保", "券商", "信托"}

**输出字段**:
- `序号` (int64): -
- `股东名称` (object): -
- `股东类型` (object): -
- `协同股东名称` (object): -
- `协同股东类型` (object): -
- `协同次数` (int64): -
- `个股详情` (object): -

**示例代码**:
```python
import akshare as ak

stock_gdfx_free_holding_teamwork_em_df = ak.stock_gdfx_free_holding_teamwork_em(symbol="社保")
print(stock_gdfx_free_holding_teamwork_em_df)
```

**标签**: stock, holding, teamwork, gdfx, 股票数据, free, em

---

#### ak.stock_gdfx_holding_teamwork_em

- **描述**: 东方财富网-数据中心-股东分析-股东协同-十大股东
- **数据源**: https://data.eastmoney.com/gdfx/HoldingAnalyse.html
- **使用限制**: 单次返回所有数据

**输入参数**:
- `symbol` (str)*: symbol="社保"; choice of {"全部", "个人", "基金", "QFII", "社保", "券商", "信托"}

**输出字段**:
- `序号` (int64): -
- `股东名称` (object): -
- `股东类型` (object): -
- `协同股东名称` (object): -
- `协同股东类型` (object): -
- `协同次数` (int64): -
- `个股详情` (object): -

**示例代码**:
```python
import akshare as ak

stock_gdfx_holding_teamwork_em_df = ak.stock_gdfx_holding_teamwork_em(symbol="社保")
print(stock_gdfx_holding_teamwork_em_df)
```

**标签**: stock, holding, teamwork, gdfx, 股票数据, em

---

#### ak.stock_zh_a_gdhs

- **描述**: 东方财富网-数据中心-特色数据-股东户数数据
- **数据源**: http://data.eastmoney.com/gdhs/
- **使用限制**: 单次获取返回所有数据

**输入参数**:
- `symbol` (str)*: symbol="20230930"; choice of {"最新", 每个季度末}, 其中 每个季度末需要写成 `20230930` 格式

**输出字段**:
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): 注意单位: 元
- `涨跌幅` (float64): 注意单位: %
- `股东户数-本次` (int64): -
- `股东户数-上次` (int64): -
- `股东户数-增减` (int64): -
- `股东户数-增减比例` (float64): 注意单位: %
- `区间涨跌幅` (float64): 注意单位: %
- `股东户数统计截止日-本次` (object): -
- `股东户数统计截止日-上次` (object): -
- `户均持股市值` (float64): -
- `户均持股数量` (float64): -
- `总市值` (float64): -
- `总股本` (float64): -
- `公告日期` (object): -

**示例代码**:
```python
import akshare as ak

stock_zh_a_gdhs_df = ak.stock_zh_a_gdhs(symbol="20230930")
print(stock_zh_a_gdhs_df)
```

**标签**: gdhs, stock, zh, 股票数据

---

#### ak.stock_zh_a_gdhs_detail_em

- **描述**: 东方财富网-数据中心-特色数据-股东户数详情
- **数据源**: https://data.eastmoney.com/gdhs/detail/000002.html
- **使用限制**: 单次获取指定 symbol 的所有数据

**输入参数**:
- `symbol` (str)*: symbol="000001"; 股票代码

**输出字段**:
- `股东户数统计截止日` (object): -
- `区间涨跌幅` (float64): 注意单位: %
- `股东户数-本次` (int64): -
- `股东户数-上次` (int64): -
- `股东户数-增减` (int64): -
- `股东户数-增减比例` (float64): 注意单位: %
- `户均持股市值` (float64): -
- `户均持股数量` (float64): -
- `总市值` (float64): -
- `总股本` (int64): -
- `股本变动` (int64): -
- `股本变动原因` (object): -
- `股东户数公告日期` (object): -
- `代码` (object): -
- `名称` (object): -

**示例代码**:
```python
import akshare as ak

stock_zh_a_gdhs_detail_em_df = ak.stock_zh_a_gdhs_detail_em(symbol="000001")
print(stock_zh_a_gdhs_detail_em_df)
```

**标签**: zh, em, stock, gdhs, 股票数据, detail

---

#### ak.stock_history_dividend_detail

- **描述**: 新浪财经-发行与分配-分红配股
- **数据源**: https://vip.stock.finance.sina.com.cn/corp/go.php/vISSUE_ShareBonus/stockid/300670.phtml
- **使用限制**: 单次获取指定股票的新浪财经-发行与分配-分红配股详情

**输入参数**:
- `symbol` (str)*: symbol="600012"; 股票代码
- `indicator` (str)*: indicator="配股"; choice of {"分红", "配股"}
- `date` (str)*: date="1994-12-24"; 分红配股的具体日期, e.g., "1994-12-24"

**输出字段**:
- `公告日期` (object): -
- `送股` (int64): 注意单位: 股
- `转增` (int64): 注意单位: 股
- `派息` (float64): 注意单位: 元; 税前
- `进度` (object): -
- `除权除息日` (object): -
- `股权登记日` (object): -
- `红股上市日` (object): -

**示例代码**:
```python
import akshare as ak

stock_history_dividend_detail_df = ak.stock_history_dividend_detail(symbol="600012", indicator="分红")
print(stock_history_dividend_detail_df)
```

**标签**: stock, 股票数据, dividend, detail, history

---

#### ak.stock_dividend_cninfo

- **描述**: 巨潮资讯-个股-历史分红
- **数据源**: http://webapi.cninfo.com.cn/#/company?companyid=600009
- **使用限制**: 单次获取指定股票的历史分红数据

**输入参数**:
- `symbol` (str)*: symbol="600009"

**输出字段**:
- `实施方案公告日期` (object): -
- `送股比例` (float64): 注意单位: 每 10 股
- `转增比例` (float64): 注意单位: 每 10 股
- `派息比例` (float64): 注意单位: 每 10 股
- `股权登记日` (object): -
- `除权日` (object): -
- `派息日` (object): -
- `股份到账日` (object): -
- `实施方案分红说明` (object): -
- `分红类型` (object): -
- `报告时间` (object): -

**示例代码**:
```python
import akshare as ak

stock_dividend_cninfo_df = ak.stock_dividend_cninfo(symbol="600009")
print(stock_dividend_cninfo_df)
```

**标签**: stock, cninfo, 历史, 股票数据, dividend

---

#### ak.stock_ipo_info

- **描述**: 新浪财经-发行与分配-新股发行
- **数据源**: https://vip.stock.finance.sina.com.cn/corp/go.php/vISSUE_NewStock/stockid/600004.phtml
- **使用限制**: 单次获取新股发行的基本信息数据

**输入参数**:
- `stock` (str)*: stock="600004"; 股票代码

**输出字段**:
- `item` (object): 所列项目
- `value` (object): 项目值

**示例代码**:
```python
import akshare as ak

stock_ipo_info_df = ak.stock_ipo_info(stock="600004")
print(stock_ipo_info_df)
```

**标签**: ipo, stock, info, 股票数据

---

#### ak.stock_add_stock

- **描述**: 新浪财经-发行与分配-增发
- **数据源**: https://vip.stock.finance.sina.com.cn/corp/go.php/vISSUE_AddStock/stockid/600004.phtml
- **使用限制**: 单次指定 symbol 的股票增发详情数据

**输入参数**:
- `symbol` (str)*: symbol="600004"; 股票代码

**输出字段**:
- `公告日期` (object): -
- `发行方式` (object): -
- `发行价格` (object): -
- `实际公司募集资金总额` (object): -
- `发行费用总额` (object): -
- `实际发行数量` (object): -

**示例代码**:
```python
import akshare as ak

stock_add_stock_df = ak.stock_add_stock(symbol="600004")
print(stock_add_stock_df)
```

**标签**: stock, add, 股票数据

---

#### ak.stock_restricted_release_queue_sina

- **描述**: 新浪财经-发行分配-限售解禁
- **数据源**: https://vip.stock.finance.sina.com.cn/q/go.php/vInvestConsult/kind/xsjj/index.phtml?symbol=sh600000
- **使用限制**: 单次获取指定 symbol 的限售解禁数据

**输入参数**:
- `symbol` (str)*: symbol="600000"; 股票代码

**输出字段**:
- `代码` (object): -
- `名称` (object): -
- `解禁日期` (object): -
- `解禁数量` (float64): 注意单位: 万股
- `解禁股流通市值` (float64): 注意单位: 亿元
- `上市批次` (int64): -
- `公告日期` (object): -

**示例代码**:
```python
import akshare as ak

stock_restricted_release_queue_sina_df = ak.stock_restricted_release_queue_sina(symbol="600000")
print(stock_restricted_release_queue_sina_df)
```

**标签**: queue, stock, 股票数据, sina, release, restricted

---

#### ak.stock_restricted_release_summary_em

- **描述**: 东方财富网-数据中心-特色数据-限售股解禁
- **数据源**: https://data.eastmoney.com/dxf/marketStatistics.html?type=day&startdate=2022-11-08&enddate=2022-12-19
- **使用限制**: 单次获取指定 symbol 在近期限售股解禁数据

**输入参数**:
- `symbol` (str)*: symbol="全部股票"; choice of {"全部股票", "沪市A股", "科创板", "深市A股", "创业板", "京市A股"}
- `start_date` (str)*: start_date="20221101"
- `end_date` (str)*: end_date="20221209"

**输出字段**:
- `序号` (int64): -
- `解禁时间` (object): -
- `当日解禁股票家数` (int64): -
- `解禁数量` (float64): 注意单位: 股
- `实际解禁数量` (float64): 注意单位: 股
- `实际解禁市值` (int64): 注意单位: 元
- `沪深300指数` (float64): -
- `沪深300指数涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_restricted_release_summary_em_df = ak.stock_restricted_release_summary_em(symbol="全部股票", start_date="20221108", end_date="20221209")
print(stock_restricted_release_summary_em_df)
```

**标签**: summary, em, stock, 股票数据, release, restricted

---

#### ak.stock_restricted_release_detail_em

- **描述**: 东方财富网-数据中心-限售股解禁-解禁详情一览
- **数据源**: https://data.eastmoney.com/dxf/detail.html
- **使用限制**: 单次获取指定时间段限售股解禁数据

**输入参数**:
- `start_date` (str)*: start_date="20221202"
- `end_date` (str)*: end_date="20241202"

**输出字段**:
- `序号` (int64): -
- `股票代码` (object): -
- `股票简称` (object): -
- `解禁时间` (object): -
- `限售股类型` (object): 注意单位: 股
- `解禁数量` (float64): 注意单位: 股
- `实际解禁数量` (float64): 注意单位: 股
- `实际解禁市值` (float64): 注意单位: 元
- `占解禁前流通市值比例` (float64): -
- `解禁前一交易日收盘价` (float64): -
- `解禁前20日涨跌幅` (float64): 注意单位: %
- `解禁后20日涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_restricted_release_detail_em_df = ak.stock_restricted_release_detail_em(start_date="20221202", end_date="20221204")
print(stock_restricted_release_detail_em_df)
```

**标签**: em, stock, 股票数据, release, detail, restricted

---

#### ak.stock_restricted_release_queue_em

- **描述**: 东方财富网-数据中心-个股限售解禁-解禁批次
- **数据源**: https://data.eastmoney.com/dxf/q/600000.html
- **使用限制**: 单次获取指定 symbol 的解禁批次数据

**输入参数**:
- `symbol` (str)*: symbol="600000"

**输出字段**:
- `序号` (int64): -
- `解禁时间` (object): -
- `解禁股东数` (int64): -
- `解禁数量` (float64): 注意单位: 股
- `实际解禁数量` (float64): 注意单位: 股
- `未解禁数量` (int64): 注意单位: 股
- `实际解禁数量市值` (float64): 注意单位: 元
- `占总市值比例` (float64): -
- `占流通市值比例` (float64): -
- `解禁前一交易日收盘价` (float64): 注意单位: 元
- `限售股类型` (object): -
- `解禁前20日涨跌幅` (float64): 注意单位: %
- `解禁后20日涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_restricted_release_queue_em_df = ak.stock_restricted_release_queue_em(symbol="600000")
print(stock_restricted_release_queue_em_df)
```

**标签**: queue, em, stock, 股票数据, release, restricted

---

#### ak.stock_restricted_release_stockholder_em

- **描述**: 东方财富网-数据中心-个股限售解禁-解禁股东
- **数据源**: https://data.eastmoney.com/dxf/q/600000.html
- **使用限制**: 单次获取指定 symbol 的解禁批次数据

**输入参数**:
- `symbol` (str)*: symbol="600000"
- `date` (str)*: date="20200904"; 通过 ak.stock_restricted_release_queue_em(symbol="600000") 获取

**输出字段**:
- `序号` (int64): -
- `股东名称` (object): -
- `解禁数量` (int64): 注意单位: 股
- `实际解禁数量` (int64): 注意单位: 股
- `解禁市值` (float64): 注意单位: 元
- `锁定期` (int64): 注意单位: 月
- `剩余未解禁数量` (int64): 注意单位: 股
- `限售股类型` (object): -
- `进度` (object): -

**示例代码**:
```python
import akshare as ak

stock_restricted_release_stockholder_em_df = ak.stock_restricted_release_stockholder_em(symbol="600000", date="20200904")
print(stock_restricted_release_stockholder_em_df)
```

**标签**: em, stock, 股票数据, stockholder, release, restricted

---

#### ak.stock_circulate_stock_holder

- **描述**: 新浪财经-股东股本-流通股东
- **数据源**: https://vip.stock.finance.sina.com.cn/corp/go.php/vCI_CirculateStockHolder/stockid/600000.phtml
- **使用限制**: 单次获取指定 symbol 的流通股东数据

**输入参数**:
- `symbol` (str)*: symbol="600000"; 股票代码

**输出字段**:
- `截止日期` (object): -
- `公告日期` (object): -
- `编号` (int64): -
- `股东名称` (object): -
- `持股数量` (int64): 注意单位: 股
- `占流通股比例` (float64): 注意单位: %
- `股本性质` (object): -

**示例代码**:
```python
import akshare as ak

stock_circulate_stock_holder_df = ak.stock_circulate_stock_holder(symbol="600000")
print(stock_circulate_stock_holder_df)
```

**标签**: stock, circulate, holder, 股票数据

---

#### ak.stock_sector_spot

- **描述**: 新浪行业-板块行情
- **数据源**: http://finance.sina.com.cn/stock/sl/
- **使用限制**: 单次获取指定的板块行情实时数据

**输入参数**:
- `indicator` (str)*: indicator="新浪行业"; choice of {"新浪行业", "启明星行业", "概念", "地域", "行业"}

**输出字段**:
- `label` (object): -
- `板块` (object): -
- `公司家数` (int64): -
- `平均价格` (float64): -
- `涨跌额` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `总成交量` (int64): 注意单位: 手
- `总成交额` (int64): 注意单位: 万元
- `股票代码` (object): -
- `个股-涨跌幅` (float64): 注意单位: %
- `个股-当前价` (float64): -
- `个股-涨跌额` (float64): -
- `股票名称` (object): -

**示例代码**:
```python
import akshare as ak

stock_industry_sina_df = ak.stock_sector_spot(indicator="新浪行业")
print(stock_industry_sina_df)
```

**标签**: stock, 股票数据, spot, sector, 行情

---

#### ak.stock_sector_detail

- **描述**: 新浪行业-板块行情-成份详情, 由于新浪网页提供的统计数据有误, 部分行业数量大于统计数
- **数据源**: http://finance.sina.com.cn/stock/sl/#area_1
- **使用限制**: 单次获取指定的新浪行业-板块行情-成份详情

**输入参数**:
- `sector` (str)*: sector="hangye_ZL01"; 通过 **ak.stock_sector_spot** 返回数据的 label 字段选择 sector

**输出字段**:
- `symbol` (object): -
- `code` (object): -
- `name` (object): -
- `trade` (float64): -
- `pricechange` (float64): -
- `changepercent` (float64): -
- `buy` (float64): -
- `sell` (float64): -
- `settlement` (float64): -
- `open` (float64): -
- `high` (float64): -
- `low` (float64): -
- `volume` (int64): -
- `amount` (int64): -
- `ticktime` (object): -
- `per` (float64): -
- `pb` (float64): -
- `mktcap` (float64): -
- `nmc` (float64): -
- `turnoverratio` (float64): -

**示例代码**:
```python
import akshare as ak

stock_sector_detail_df = ak.stock_sector_detail(sector="hangye_ZL01")
print(stock_sector_detail_df)
```

**标签**: detail, stock, 股票数据, sector, 行情

---

#### ak.stock_info_a_code_name

- **描述**: 沪深京 A 股股票代码和股票简称数据
- **数据源**: 沪深京三个交易所
- **使用限制**: 单次获取所有 A 股股票代码和简称数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `code` (object): -
- `name` (object): -

**示例代码**:
```python
import akshare as ak

stock_info_a_code_name_df = ak.stock_info_a_code_name()
print(stock_info_a_code_name_df)
```

**标签**: stock, info, name, 股票数据, 股票, code

---

#### ak.stock_info_sh_name_code

- **描述**: 上海证券交易所股票代码和简称数据
- **数据源**: https://www.sse.com.cn/assortment/stock/list/share/
- **使用限制**: 单次获取所有上海证券交易所股票代码和简称数据

**输入参数**:
- `symbol` (str)*: symbol="主板A股"; choice of {"主板A股", "主板B股", "科创板"}

**输出字段**:
- `证券代码` (object): -
- `证券简称` (object): -
- `公司全称` (object): -
- `上市日期` (object): -

**示例代码**:
```python
import akshare as ak

stock_info_sh_name_code_df = ak.stock_info_sh_name_code(symbol="主板A股")
print(stock_info_sh_name_code_df)
```

**标签**: stock, info, name, 股票数据, sh, 股票, code

---

#### ak.stock_info_sz_name_code

- **描述**: 深证证券交易所股票代码和股票简称数据
- **数据源**: https://www.szse.cn/market/product/stock/list/index.html
- **使用限制**: 单次获取深证证券交易所股票代码和简称数据

**输入参数**:
- `symbol` (str)*: symbol="A股列表"; choice of {"A股列表", "B股列表", "CDR列表", "AB股列表"}

**输出字段**:
- `板块` (object): -
- `A股代码` (object): -
- `A股简称` (object): -
- `A股上市日期` (object): -
- `A股总股本` (object): -
- `A股流通股本` (object): -
- `所属行业` (object): -

**示例代码**:
```python
import akshare as ak

stock_info_sz_name_code_df = ak.stock_info_sz_name_code(symbol="A股列表")
print(stock_info_sz_name_code_df)
```

**标签**: stock, info, name, sz, 股票数据, 股票, code

---

#### ak.stock_info_bj_name_code

- **描述**: 北京证券交易所股票代码和简称数据
- **数据源**: https://www.bse.cn/nq/listedcompany.html
- **使用限制**: 单次获取北京证券交易所所有的股票代码和简称数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `证券代码` (object): -
- `证券简称` (object): -
- `总股本` (int64): 注意单位: 股
- `流通股本` (int64): 注意单位: 股
- `上市日期` (object): -
- `所属行业` (object): -
- `地区` (object): -
- `报告日期` (object): -

**示例代码**:
```python
import akshare as ak

stock_info_bj_name_code_df = ak.stock_info_bj_name_code()
print(stock_info_bj_name_code_df)
```

**标签**: stock, info, name, 股票数据, bj, 股票, code

---

#### ak.stock_info_sz_delist

- **描述**: 深证证券交易所终止/暂停上市股票
- **数据源**: https://www.szse.cn/market/stock/suspend/index.html
- **使用限制**: 单次获取深证证券交易所终止/暂停上市数据

**输入参数**:
- `symbol` (str)*: symbol="终止上市公司"; choice of {"暂停上市公司", "终止上市公司"}

**输出字段**:
- `证券代码` (object): -
- `证券简称` (object): -
- `上市日期` (object): -
- `终止上市日期` (object): -

**示例代码**:
```python
import akshare as ak

stock_info_sz_delist_df = ak.stock_info_sz_delist(symbol="终止上市公司")
print(stock_info_sz_delist_df)
```

**标签**: stock, delist, info, sz, 股票数据, 股票

---

#### ak.stock_staq_net_stop

- **描述**: 东方财富网-行情中心-沪深个股-两网及退市
- **数据源**: https://quote.eastmoney.com/center/gridlist.html#staq_net_board
- **使用限制**: 单次获取所有两网及退市的股票数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -

**示例代码**:
```python
import akshare as ak

stock_staq_net_stop_df = ak.stock_staq_net_stop()
print(stock_staq_net_stop_df)
```

**标签**: stock, net, stop, staq, 股票数据, 行情

---

#### ak.stock_info_sh_delist

- **描述**: 上海证券交易所暂停/终止上市股票
- **数据源**: https://www.sse.com.cn/assortment/stock/list/delisting/
- **使用限制**: 单次获取上海证券交易所暂停/终止上市股票

**输入参数**:
- `symbol` (str)*: symbol="全部"; choice of {"全部", "沪市", "科创板"}

**输出字段**:
- `公司代码` (object): -
- `公司简称` (object): -
- `上市日期` (object): -
- `暂停上市日期` (object): -

**示例代码**:
```python
import akshare as ak

stock_info_sh_delist_df = ak.stock_info_sh_delist(symbol="全部")
print(stock_info_sh_delist_df)
```

**标签**: stock, delist, info, 股票数据, sh, 股票

---

#### ak.stock_info_change_name

- **描述**: 新浪财经-股票曾用名
- **数据源**: https://vip.stock.finance.sina.com.cn/corp/go.php/vCI_CorpInfo/stockid/300378.phtml
- **使用限制**: 单次指定 symbol 的所有历史曾用名称

**输入参数**:
- `symbol` (str)*: symbol="000503"; 股票代码

**输出字段**:
- `index` (int64): -
- `name` (object): -

**示例代码**:
```python
import akshare as ak

stock_info_change_name_list = ak.stock_info_change_name(symbol="000503")
print(stock_info_change_name_list)
```

**标签**: stock, change, info, name, 股票数据, 股票

---

#### ak.stock_info_sz_change_name

- **描述**: 深证证券交易所-市场数据-股票数据-名称变更
- **数据源**: https://www.szse.cn/www/market/stock/changename/index.html
- **使用限制**: 单次获取所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="全称变更"; choice of {"全称变更", "简称变更"}

**输出字段**:
- `变更日期` (object): -
- `证券代码` (object): -
- `证券简称` (object): -
- `变更前全称` (object): -
- `变更后全称` (object): -

**示例代码**:
```python
import akshare as ak

stock_info_sz_change_name_df = ak.stock_info_sz_change_name(symbol="全称变更")
print(stock_info_sz_change_name_df)
```

**标签**: stock, change, info, name, sz, 股票数据, 股票

---

#### ak.stock_fund_stock_holder

- **描述**: 新浪财经-股本股东-基金持股
- **数据源**: https://vip.stock.finance.sina.com.cn/corp/go.php/vCI_FundStockHolder/stockid/600004.phtml
- **使用限制**: 新浪财经-股本股东-基金持股所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="600004"; 股票代码

**输出字段**:
- `基金名称` (object): -
- `基金代码` (object): -
- `持仓数量` (int64): 注意单位: 股
- `占流通股比例` (float64): 注意单位: %
- `持股市值` (int64): 注意单位: 元
- `占净值比例` (float64): 注意单位: %
- `截止日期` (object): -

**示例代码**:
```python
import akshare as ak

stock_fund_stock_holder_df = ak.stock_fund_stock_holder(symbol="601318")
print(stock_fund_stock_holder_df)
```

**标签**: 基金, stock, 股票数据, fund, holder

---

#### ak.stock_main_stock_holder

- **描述**: 新浪财经-股本股东-主要股东
- **数据源**: https://vip.stock.finance.sina.com.cn/corp/go.php/vCI_StockHolder/stockid/600004.phtml
- **使用限制**: 单次获取所有历史数据

**输入参数**:
- `stock` (str)*: stock="600004"; 股票代码

**输出字段**:
- `编号` (object): -
- `股东名称` (object): -
- `持股数量` (float64): 注意单位: 股
- `持股比例` (float64): 注意单位: %
- `股本性质` (object): -
- `截至日期` (object): -
- `公告日期` (object): -
- `股东说明` (object): -
- `股东总数` (float64): -
- `平均持股数` (float64): 备注: 按总股本计算

**示例代码**:
```python
import akshare as ak

stock_main_stock_holder_df = ak.stock_main_stock_holder(stock="600004")
print(stock_main_stock_holder_df)
```

**标签**: stock, holder, main, 股票数据

---

#### ak.stock_institute_hold

- **描述**: 新浪财经-机构持股-机构持股一览表
- **数据源**: https://vip.stock.finance.sina.com.cn/q/go.php/vComStockHold/kind/jgcg/index.phtml
- **使用限制**: 单次获取所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="20051"; 从 2005 年开始, {"一季报":1, "中报":2 "三季报":3 "年报":4}, e.g., "20191", 其中的 1 表示一季报; "20193", 其中的 3 表示三季报;

**输出字段**:
- `证券代码` (object): -
- `证券简称` (object): -
- `机构数` (int64): -
- `机构数变化` (int64): -
- `持股比例` (float64): 注意单位: %
- `持股比例增幅` (float64): 注意单位: %
- `占流通股比例` (float64): 注意单位: %
- `占流通股比例增幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_institute_hold_df = ak.stock_institute_hold(symbol="20201")
print(stock_institute_hold_df)
```

**标签**: stock, hold, institute, 股票数据

---

#### ak.stock_institute_hold_detail

- **描述**: 新浪财经-机构持股-机构持股详情
- **数据源**: http://vip.stock.finance.sina.com.cn/q/go.php/vComStockHold/kind/jgcg/index.phtml
- **使用限制**: 单次所有历史数据

**输入参数**:
- `stock` (str)*: stock="300003"; 股票代码
- `quarter` (str)*: quarter="20201"; 从 2005 年开始, {"一季报":1, "中报":2 "三季报":3 "年报":4}, e.g., "20191", 其中的 1 表示一季报; "20193", 其中的 3 表示三季报;

**输出字段**:
- `持股机构类型` (object): -
- `持股机构代码` (object): -
- `持股机构简称` (object): -
- `持股机构全称` (object): -
- `持股数` (float64): 注意单位: 万股
- `最新持股数` (float64): 注意单位: 万股
- `持股比例` (float64): 注意单位: %
- `最新持股比例` (float64): 注意单位: %
- `占流通股比例` (float64): 注意单位: %
- `最新占流通股比例` (float64): 注意单位: %
- `持股比例增幅` (float64): 注意单位: %
- `占流通股比例增幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_institute_hold_detail_df = ak.stock_institute_hold_detail(stock="300003", quarter="20201")
print(stock_institute_hold_detail_df)
```

**标签**: institute, stock, hold, 股票数据, detail

---

#### ak.stock_institute_recommend

- **描述**: 新浪财经-机构推荐池-具体指标的数据
- **数据源**: http://stock.finance.sina.com.cn/stock/go.php/vIR_RatingNewest/index.phtml
- **使用限制**: 单次获取新浪财经-机构推荐池-具体指标的所有数据

**输入参数**:
- `symbol` (str)*: symbol="行业关注度"; choice of {'最新投资评级', '上调评级股票', '下调评级股票', '股票综合评级', '首次评级股票', '目标涨幅排名', '机构关注度', '行业关注度', '投资评级选股'}

**输出字段**:
- `-` (-): 根据特定 indicator 而定

**示例代码**:
```python
import akshare as ak

stock_institute_recommend_df = ak.stock_institute_recommend(symbol="投资评级选股")
print(stock_institute_recommend_df)
```

**标签**: recommend, stock, institute, 股票数据

---

#### ak.stock_institute_recommend_detail

- **描述**: 新浪财经-机构推荐池-股票评级记录
- **数据源**: http://stock.finance.sina.com.cn/stock/go.php/vIR_StockSearch/key/sz000001.phtml
- **使用限制**: 单次获取新浪财经-机构推荐池-股票评级记录的所有数据

**输入参数**:
- `symbol` (str)*: symbol="000001"

**输出字段**:
- `股票代码` (str): -
- `股票名称` (str): -
- `目标价` (str): -
- `最新评级` (str): -
- `评级机构` (str): -
- `分析师` (str): -
- `行业` (str): -
- `评级日期` (str): -

**示例代码**:
```python
import akshare as ak

stock_institute_recommend_detail_df = ak.stock_institute_recommend_detail(symbol="002709")
print(stock_institute_recommend_detail_df)
```

**标签**: 股票, institute, recommend, stock, 股票数据, detail

---

#### ak.stock_rank_forecast_cninfo

- **描述**: 巨潮资讯-数据中心-评级预测-投资评级
- **数据源**: https://webapi.cninfo.com.cn/#/thematicStatistics
- **使用限制**: 单次获取指定交易日的所有数据

**输入参数**:
- `date` (str)*: date="20210910"; 交易日

**输出字段**:
- `证券代码` (object): -
- `证券简称` (object): -
- `发布日期` (object): -
- `研究机构简称` (object): -
- `研究员名称` (object): -
- `投资评级` (object): -
- `是否首次评级` (object): -
- `评级变化` (object): -
- `前一次投资评级` (object): -
- `目标价格-下限` (float64): -
- `目标价格-上限` (float64): -

**示例代码**:
```python
import akshare as ak

stock_rank_forecast_cninfo_df = ak.stock_rank_forecast_cninfo(date="20230817")
print(stock_rank_forecast_cninfo_df)
```

**标签**: stock, rank, cninfo, 股票数据, forecast

---

#### ak.stock_industry_clf_hist_sw

- **描述**: 申万宏源研究-行业分类-全部行业分类
- **数据源**: http://www.swhyresearch.com/institute_sw/allIndex/downloadCenter/industryType
- **使用限制**: 单次获取所有个股的行业分类变动历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `symbol` (object): 股票代码
- `start_date` (object): 计入日期
- `industry_code` (object): 申万行业代码
- `update_time` (object): 更新日期

**示例代码**:
```python
import akshare as ak

stock_industry_clf_hist_sw_df = ak.stock_industry_clf_hist_sw()
print(stock_industry_clf_hist_sw_df)
```

**标签**: industry, stock, sw, 股票数据, hist, clf

---

#### ak.stock_industry_pe_ratio_cninfo

- **描述**: 巨潮资讯-数据中心-行业分析-行业市盈率
- **数据源**: http://webapi.cninfo.com.cn/#/thematicStatistics
- **使用限制**: 单次获取指定 symbol 在指定交易日的所有数据; 只能获取近期的数据

**输入参数**:
- `symbol` (str)*: symbol="证监会行业分类"; choice of {"证监会行业分类", "国证行业分类"}
- `date` (str)*: date="20210910"; 交易日

**输出字段**:
- `变动日期` (object): -
- `行业分类` (object): -
- `行业层级` (int64): -
- `行业编码` (object): -
- `行业名称` (object): -
- `公司数量` (float64): -
- `纳入计算公司数量` (float64): -
- `总市值-静态` (float64): 注意单位: 亿元
- `净利润-静态` (float64): 注意单位: 亿元
- `静态市盈率-加权平均` (float64): -
- `静态市盈率-中位数` (float64): -
- `静态市盈率-算术平均` (float64): -

**示例代码**:
```python
import akshare as ak

stock_industry_pe_ratio_cninfo_df = ak.stock_industry_pe_ratio_cninfo(symbol="国证行业分类", date="20240617")
print(stock_industry_pe_ratio_cninfo_df)
```

**标签**: industry, stock, ratio, cninfo, 股票数据, pe

---

#### ak.stock_new_gh_cninfo

- **描述**: 巨潮资讯-数据中心-新股数据-新股过会
- **数据源**: https://webapi.cninfo.com.cn/#/xinguList
- **使用限制**: 单次获取近一年所有新股过会的数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `公司名称` (object): -
- `上会日期` (object): -
- `审核类型` (object): -
- `审议内容` (object): -
- `审核结果` (object): -
- `审核公告日` (object): -

**示例代码**:
```python
import akshare as ak

stock_new_gh_cninfo_df = ak.stock_new_gh_cninfo()
print(stock_new_gh_cninfo_df)
```

**标签**: stock, cninfo, new, 股票数据, gh

---

#### ak.stock_new_ipo_cninfo

- **描述**: 巨潮资讯-数据中心-新股数据-新股发行
- **数据源**: https://webapi.cninfo.com.cn/#/xinguList
- **使用限制**: 单次获取近三年所有新股发行的数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `证劵代码` (object): -
- `证券简称` (object): -
- `上市日期` (object): -
- `申购日期` (object): -
- `发行价` (float64): 注意单位: 元
- `总发行数量` (float64): 注意单位: 万股
- `发行市盈率` (float64): -
- `上网发行中签率` (float64): 注意单位: %
- `摇号结果公告日` (object): -
- `中签公告日` (object): -
- `中签缴款日` (object): -
- `网上申购上限` (float64): -
- `上网发行数量` (float64): -

**示例代码**:
```python
import akshare as ak

stock_new_ipo_cninfo_df = ak.stock_new_ipo_cninfo()
print(stock_new_ipo_cninfo_df)
```

**标签**: stock, ipo, cninfo, new, 股票数据

---

#### ak.stock_share_hold_change_sse

- **描述**: 上海证券交易所-披露-监管信息公开-公司监管-董董监高人员股份变动
- **数据源**: http://www.sse.com.cn/disclosure/credibility/supervision/change/
- **使用限制**: 单次获取指定 symbol 的数据

**输入参数**:
- `symbol` (str)*: symbol="600000"; choice of {"全部", "具体股票代码"}

**输出字段**:
- `公司代码` (object): -
- `公司名称` (object): -
- `姓名` (object): -
- `职务` (object): -
- `股票种类` (object): -
- `货币种类` (object): -
- `本次变动前持股数` (int64): -
- `变动数` (int64): -
- `本次变动平均价格` (float64): -
- `变动后持股数` (int64): -
- `变动原因` (object): -
- `变动日期` (object): -
- `填报日期` (object): -

**示例代码**:
```python
import akshare as ak

stock_share_hold_change_sse_df = ak.stock_share_hold_change_sse(symbol="600000")
print(stock_share_hold_change_sse_df)
```

**标签**: sse, stock, change, hold, share, 股票数据

---

#### ak.stock_share_hold_change_szse

- **描述**: 深圳证券交易所-信息披露-监管信息公开-董监高人员股份变动
- **数据源**: http://www.szse.cn/disclosure/supervision/change/index.html
- **使用限制**: 单次获取指定 symbol 的数据

**输入参数**:
- `symbol` (str)*: symbol="001308"; choice of {"全部", "具体股票代码"}

**输出字段**:
- `证券代码` (object): -
- `证券简称` (object): -
- `董监高姓名` (object): -
- `变动日期` (object): -
- `变动股份数量` (float64): 注意单位: 万股
- `成交均价` (float64): -
- `变动原因` (object): -
- `变动比例` (float64): 注意单位: 千分之一
- `当日结存股数` (float64): 注意单位: 万股
- `股份变动人姓名` (object): -
- `职务` (object): -
- `变动人与董监高的关系` (object): -

**示例代码**:
```python
import akshare as ak

stock_share_hold_change_szse_df = ak.stock_share_hold_change_szse(symbol="001308")
print(stock_share_hold_change_szse_df)
```

**标签**: stock, change, hold, share, szse, 股票数据

---

#### ak.stock_share_hold_change_bse

- **描述**: 北京证券交易所-信息披露-监管信息-董监高及相关人员持股变动
- **数据源**: https://www.bse.cn/disclosure/djg_sharehold_change.html
- **使用限制**: 单次获取指定 symbol 的数据

**输入参数**:
- `symbol` (str)*: symbol="430489"; choice of {"全部", "具体股票代码"}

**输出字段**:
- `代码` (object): -
- `简称` (object): -
- `姓名` (object): -
- `职务` (object): -
- `变动日期` (object): -
- `变动股数` (float64): 注意单位: 万股
- `变动前持股数` (float64): 注意单位: 万股
- `变动后持股数` (float64): 注意单位: 万股
- `变动均价` (float64): 注意单位: 元
- `变动原因` (object): -

**示例代码**:
```python
import akshare as ak

stock_share_hold_change_bse_df = ak.stock_share_hold_change_bse(symbol="430489")
print(stock_share_hold_change_bse_df)
```

**标签**: bse, stock, change, hold, share, 股票数据

---

#### ak.stock_hold_num_cninfo

- **描述**: 巨潮资讯-数据中心-专题统计-股东股本-股东人数及持股集中度
- **数据源**: https://webapi.cninfo.com.cn/#/thematicStatistics
- **使用限制**: 单次指定 date 的股东人数及持股集中度数据, 从 20170331 开始

**输入参数**:
- `date` (str)*: date="20210630"; choice of {"XXXX0331", "XXXX0630", "XXXX0930", "XXXX1231"}; 从 20170331 开始

**输出字段**:
- `证劵代码` (object): -
- `证券简称` (object): -
- `变动日期` (object): -
- `本期股东人数` (int64): -
- `上期股东人数` (float64): -
- `股东人数增幅` (float64): 注意单位: %
- `本期人均持股数量` (int64): 注意单位: 万股
- `上期人均持股数量` (float64): 注意单位: %
- `人均持股数量增幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_hold_num_cninfo_df = ak.stock_hold_num_cninfo(date="20210630")
print(stock_hold_num_cninfo_df)
```

**标签**: num, stock, hold, cninfo, 股票数据

---

#### ak.stock_hold_change_cninfo

- **描述**: 巨潮资讯-数据中心-专题统计-股东股本-股本变动
- **数据源**: https://webapi.cninfo.com.cn/#/thematicStatistics
- **使用限制**: 单次指定 symbol 的股本变动数据

**输入参数**:
- `symbol` (str)*: symbol="全部"; choice of {"深市主板", "沪市", "创业板", "科创板", "北交所", "全部"}

**输出字段**:
- `证券代码` (object): -
- `证券简称` (object): -
- `交易市场` (object): -
- `公告日期` (object): -
- `变动日期` (object): -
- `变动原因` (object): -
- `总股本` (float64): 单位: 万股
- `已流通股份` (float64): 单位: 万股
- `已流通比例` (float64): 单位: %
- `流通受限股份` (float64): 单位: 万股

**示例代码**:
```python
import akshare as ak

stock_hold_change_cninfo_df = ak.stock_hold_change_cninfo(symbol="全部")
print(stock_hold_change_cninfo_df)
```

**标签**: stock, change, hold, cninfo, 股票数据

---

#### ak.stock_hold_control_cninfo

- **描述**: 巨潮资讯-数据中心-专题统计-股东股本-实际控制人持股变动
- **数据源**: https://webapi.cninfo.com.cn/#/thematicStatistics
- **使用限制**: 单次指定 symbol 的实际控制人持股变动数据, 从 2010 开始

**输入参数**:
- `symbol` (str)*: symbol="全部"; choice of {"单独控制", "实际控制人", "一致行动人", "家族控制", "全部"}; 从 2010 开始

**输出字段**:
- `证劵代码` (object): -
- `证券简称` (object): -
- `变动日期` (object): -
- `实际控制人名称` (object): -
- `控股数量` (float64): 注意单位: 万股
- `控股比例` (float64): 注意单位: %
- `直接控制人名称` (object): -
- `控制类型` (object): -

**示例代码**:
```python
import akshare as ak

stock_hold_control_cninfo_df = ak.stock_hold_control_cninfo(symbol="全部")
print(stock_hold_control_cninfo_df)
```

**标签**: stock, control, hold, cninfo, 股票数据

---

#### ak.stock_hold_management_detail_cninfo

- **描述**: 巨潮资讯-数据中心-专题统计-股东股本-高管持股变动明细
- **数据源**: https://webapi.cninfo.com.cn/#/thematicStatistics
- **使用限制**: 单次指定 symbol 的高管持股变动明细数据, 返回近一年的数据

**输入参数**:
- `symbol` (str)*: symbol="增持"; choice of {"增持", "减持"}

**输出字段**:
- `证劵代码` (object): -
- `证券简称` (object): -
- `截止日期` (object): -
- `公告日期` (object): -
- `高管姓名` (object): -
- `董监高姓名` (object): -
- `董监高职务` (object): -
- `变动人与董监高关系` (object): -
- `期初持股数量` (float64): 注意单位: 万股
- `期末持股数量` (float64): 注意单位: 万股
- `变动数量` (float64): -
- `变动比例` (int64): 注意单位: %
- `成交均价` (float64): 注意单位: 元
- `期末市值` (float64): 注意单位: 万元
- `持股变动原因` (object): -
- `数据来源` (object): -

**示例代码**:
```python
import akshare as ak

stock_hold_management_detail_cninfo_df = ak.stock_hold_management_detail_cninfo(symbol="增持")
print(stock_hold_management_detail_cninfo_df)
```

**标签**: stock, management, hold, cninfo, 股票数据, detail

---

#### ak.stock_hold_management_detail_em

- **描述**: 东方财富网-数据中心-特色数据-高管持股-董监高及相关人员持股变动明细
- **数据源**: https://data.eastmoney.com/executive/list.html
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `代码` (object): -
- `名称` (object): -
- `变动人` (object): -
- `变动股数` (int64): -
- `成交均价` (int64): -
- `变动金额` (float64): -
- `变动原因` (object): -
- `变动比例` (float64): -
- `变动后持股数` (float64): -
- `持股种类` (object): -
- `董监高人员姓名` (object): -
- `职务` (object): -
- `变动人与董监高的关系` (object): -
- `开始时持有` (float64): -
- `结束后持有` (float64): -

**示例代码**:
```python
import akshare as ak

stock_hold_management_detail_em_df = ak.stock_hold_management_detail_em()
print(stock_hold_management_detail_em_df)
```

**标签**: em, stock, management, hold, 股票数据, detail

---

#### ak.stock_hold_management_person_em

- **描述**: 东方财富网-数据中心-特色数据-高管持股-人员增减持股变动明细
- **数据源**: https://data.eastmoney.com/executive/personinfo.html?name=%E5%90%B4%E8%BF%9C&code=001308
- **使用限制**: 单次返回指定 symbol 和 name 的数据

**输入参数**:
- `symbol` (str)*: symbol="001308"; 股票代码
- `name` (str)*: name="吴远"; 高管名称

**输出字段**:
- `日期` (object): -
- `代码` (object): -
- `名称` (object): -
- `变动人` (object): -
- `变动股数` (int64): -
- `成交均价` (int64): -
- `变动金额` (float64): -
- `变动原因` (object): -
- `变动比例` (float64): -
- `变动后持股数` (float64): -
- `持股种类` (object): -
- `董监高人员姓名` (object): -
- `职务` (object): -
- `变动人与董监高的关系` (object): -
- `开始时持有` (float64): -
- `结束后持有` (float64): -

**示例代码**:
```python
import akshare as ak

stock_hold_management_person_em_df = ak.stock_hold_management_person_em(symbol="001308", name="孙建华")
print(stock_hold_management_person_em_df)
```

**标签**: stock, management, hold, person, 股票数据, em

---

#### ak.stock_cg_guarantee_cninfo

- **描述**: 巨潮资讯-数据中心-专题统计-公司治理-对外担保
- **数据源**: https://webapi.cninfo.com.cn/#/thematicStatistics
- **使用限制**: 单次指定 symbol 和起始日期的对外担保数据

**输入参数**:
- `symbol` (str)*: symbol="全部"; choice of {"全部", "深市主板", "沪市", "创业板", "科创板"}
- `start_date` (str)*: start_date="20180630"
- `end_date` (str)*: end_date="20210927"

**输出字段**:
- `证劵代码` (object): -
- `证券简称` (object): -
- `公告统计区间` (object): -
- `担保笔数` (int64): -
- `担保金额` (float64): 注意单位: 万元
- `归属于母公司所有者权益` (float64): 注意单位: 万元
- `担保金融占净资产比例` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_corporate_governance_guarantee_df = ak.stock_cg_guarantee_cninfo(symbol="全部", start_date="20180630", end_date="20210927")
print(stock_corporate_governance_guarantee_df)
```

**标签**: stock, guarantee, cninfo, 股票数据, cg

---

#### ak.stock_cg_lawsuit_cninfo

- **描述**: 巨潮资讯-数据中心-专题统计-公司治理-公司诉讼
- **数据源**: http://webapi.cninfo.com.cn/#/thematicStatistics
- **使用限制**: 单次指定 symbol 和起始日期的公司诉讼数据

**输入参数**:
- `symbol` (str)*: symbol="全部"; choice of {"全部", "深市主板", "沪市", "创业板", "科创板"}
- `start_date` (str)*: start_date="20180630"
- `end_date` (str)*: end_date="20210927"

**输出字段**:
- `证劵代码` (object): -
- `证券简称` (object): -
- `公告统计区间` (object): -
- `诉讼次数` (int64): -
- `诉讼金额` (float64): 注意单位: 万元

**示例代码**:
```python
import akshare as ak

stock_cg_lawsuit_cninfo_df = ak.stock_cg_lawsuit_cninfo(symbol="全部", start_date="20180630", end_date="20210927")
print(stock_cg_lawsuit_cninfo_df)
```

**标签**: stock, lawsuit, cninfo, 股票数据, cg

---

#### ak.stock_cg_equity_mortgage_cninfo

- **描述**: 巨潮资讯-数据中心-专题统计-公司治理-股权质押
- **数据源**: https://webapi.cninfo.com.cn/#/thematicStatistics
- **使用限制**: 单次指定 date 的股权质押数据

**输入参数**:
- `date` (str)*: date="20210930"

**输出字段**:
- `股票代码` (object): -
- `股票简称` (object): -
- `公告日期` (object): -
- `出质人` (object): -
- `质权人` (object): -
- `质押数量` (float64): 注意单位: 万股
- `占总股本比例` (float64): 注意单位: %
- `质押解除数量` (float64): 注意单位: 万股
- `质押事项` (object): 注意单位: 万元
- `累计质押占总股本比例` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_cg_equity_mortgage_cninfo_df = ak.stock_cg_equity_mortgage_cninfo(date="20210930")
print(stock_cg_equity_mortgage_cninfo_df)
```

**标签**: stock, mortgage, equity, cninfo, 股票数据, cg

---

#### ak.stock_price_js

- **描述**: 美港电讯-美港目标价数据
- **数据源**: https://www.ushknews.com/report.html
- **使用限制**: 单次获取所有数据, 数据从 2019-至今; 该接口暂时不能使用

**输入参数**:
- `symbol` (str)*: symbol="us"; choice of {"us", "hk"}

**输出字段**:
- `日期` (object): -
- `个股名称` (object): -
- `评级` (object): -
- `先前目标价` (float64): -
- `最新目标价` (float64): -
- `机构名称` (object): -

**示例代码**:
```python
import akshare as ak

stock_price_js_df = ak.stock_price_js(symbol="us")
print(stock_price_js_df)
```

**标签**: stock, price, js, 股票数据

---

#### ak.stock_qsjy_em

- **描述**: 东方财富网-数据中心-特色数据-券商业绩月报
- **数据源**: http://data.eastmoney.com/other/qsjy.html
- **使用限制**: 单次获取所有数据, 数据从 201006-202007, 月频率

**输入参数**:
- `date` (str)*: date="20200430"; 输入需要查询月份的最后一天的日期

**输出字段**:
- `简称` (object): -
- `代码` (object): -
- `当月净利润-净利润` (float64): 注意单位: 万元
- `当月净利润-同比增长` (float64): -
- `当月净利润-环比增长` (float64): -
- `当年累计净利润-累计净利润` (float64): 注意单位: 万元
- `当年累计净利润-同比增长` (float64): -
- `当月营业收入-营业收入` (float64): 注意单位: 万元
- `当月营业收入-环比增长` (float64): -
- `当月营业收入-同比增长` (float64): -
- `当年累计营业收入-累计营业收入` (float64): 注意单位: 万元
- `当年累计营业收入-同比增长` (float64): -
- `净资产-净资产` (float64): 注意单位: 万元
- `净资产-同比增长` (float64): -

**示例代码**:
```python
import akshare as ak

stock_qsjy_em_df = ak.stock_qsjy_em(date="20200430")
print(stock_qsjy_em_df)
```

**标签**: stock, qsjy, em, 股票数据

---

#### ak.stock_a_indicator_lg

- **描述**: 乐咕乐股-A 股个股指标: 市盈率, 市净率, 股息率
- **数据源**: https://www.legulegu.com/stocklist
- **使用限制**: 单次获取指定 symbol 的所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="000001"; 参见 **ak.stock_a_indicator_lg(symbol="all")** 获取股票代码

**输出字段**:
- `trade_date` (object): 交易日
- `pe` (float64): 市盈率
- `pe_ttm` (float64): 市盈率TTM
- `pb` (float64): 市净率
- `ps` (float64): 市销率
- `ps_ttm` (float64): 市销率TTM
- `dv_ratio` (float64): 股息率
- `dv_ttm` (float64): 股息率TTM
- `total_mv` (float64): 总市值

**示例代码**:
```python
import akshare as ak

stock_a_indicator_lg_df = ak.stock_a_indicator_lg(symbol="000001")
print(stock_a_indicator_lg_df)
```

**标签**: lg, stock, indicator, 股票数据

---

#### ak.stock_a_gxl_lg

- **描述**: 乐咕乐股-股息率-A 股股息率
- **数据源**: https://legulegu.com/stockdata/guxilv
- **使用限制**: 单次获取指定 symbol 的所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="上证A股"; choice of {"上证A股", "深证A股", "创业板", "科创板"}

**输出字段**:
- `日期` (object): -
- `股息率` (float64): -

**示例代码**:
```python
import akshare as ak

stock_a_gxl_lg_df = ak.stock_a_gxl_lg(symbol="上证A股")
print(stock_a_gxl_lg_df)
```

**标签**: lg, stock, gxl, 股票数据

---

#### ak.stock_hk_gxl_lg

- **描述**: 乐咕乐股-股息率-恒生指数股息率
- **数据源**: https://legulegu.com/stockdata/market/hk/dv/hsi
- **使用限制**: 单次获取所有月度历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `股息率` (float64): -

**示例代码**:
```python
import akshare as ak

stock_hk_gxl_lg_df = ak.stock_hk_gxl_lg()
print(stock_hk_gxl_lg_df)
```

**标签**: lg, gxl, stock, 指数, hk, 股票数据

---

#### ak.stock_a_congestion_lg

- **描述**: 乐咕乐股-大盘拥挤度
- **数据源**: https://legulegu.com/stockdata/ashares-congestion
- **使用限制**: 单次获取近 4 年的历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `date` (object): 日期
- `close` (float64): 收盘价
- `congestion` (float64): 拥挤度

**示例代码**:
```python
import akshare as ak

stock_a_congestion_lg_df = ak.stock_a_congestion_lg()
print(stock_a_congestion_lg_df)
```

**标签**: lg, stock, congestion, 股票数据

---

#### ak.stock_ebs_lg

- **描述**: 乐咕乐股-股债利差
- **数据源**: https://legulegu.com/stockdata/equity-bond-spread
- **使用限制**: 单次所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `沪深300指数` (float64): -
- `股债利差` (float64): -
- `股债利差均线` (float64): -

**示例代码**:
```python
import akshare as ak

stock_ebs_lg_df = ak.stock_ebs_lg()
print(stock_ebs_lg_df)
```

**标签**: ebs, lg, stock, 股票数据

---

#### ak.stock_buffett_index_lg

- **描述**: 乐估乐股-底部研究-巴菲特指标
- **数据源**: https://legulegu.com/stockdata/marketcap-gdp
- **使用限制**: 单次获取所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): 交易日
- `收盘价` (float64): -
- `总市值` (float64): A股收盘价*已发行股票总股本（A股+B股+H股）
- `GDP` (float64): 上年度国内生产总值（例如：2019年，则取2018年GDP）
- `近十年分位数` (float64): 当前"总市值/GDP"在历史数据上的分位数
- `总历史分位数` (float64): 当前"总市值/GDP"在历史数据上的分位数

**示例代码**:
```python
import akshare as ak

stock_buffett_index_lg_df = ak.stock_buffett_index_lg()
print(stock_buffett_index_lg_df)
```

**标签**: lg, stock, index, buffett, 股票数据

---

#### ak.stock_a_ttm_lyr

- **描述**: 乐咕乐股-A 股等权重市盈率与中位数市盈率
- **数据源**: https://www.legulegu.com/stockdata/a-ttm-lyr
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `date` (object): 日期
- `middlePETTM` (float64): 全A股滚动市盈率(TTM)中位数
- `averagePETTM` (float64): 全A股滚动市盈率(TTM)等权平均
- `middlePELYR` (float64): 全A股静态市盈率(LYR)中位数
- `averagePELYR` (float64): 全A股静态市盈率(LYR)等权平均
- `quantileInAllHistoryMiddlePeTtm` (float64): 当前"TTM(滚动市盈率)中位数"在历史数据上的分位数
- `quantileInRecent10YearsMiddlePeTtm` (float64): 当前"TTM(滚动市盈率)中位数"在最近10年数据上的分位数
- `quantileInAllHistoryAveragePeTtm` (float64): 当前"TTM(滚动市盈率)等权平均"在历史数据上的分位数
- `quantileInRecent10YearsAveragePeTtm` (float64): 当前"TTM(滚动市盈率)等权平均"在在最近10年数据上的分位数
- `quantileInAllHistoryMiddlePeLyr` (float64): 当前"LYR(静态市盈率)中位数"在历史数据上的分位数
- `quantileInRecent10YearsMiddlePeLyr` (float64): 当前"LYR(静态市盈率)中位数"在最近10年数据上的分位数
- `quantileInAllHistoryAveragePeLyr` (float64): 当前"LYR(静态市盈率)等权平均"在历史数据上的分位数
- `quantileInRecent10YearsAveragePeLyr` (float64): 当前"LYR(静态市盈率)等权平均"在最近10年数据上的分位数
- `close` (float64): 沪深300指数

**示例代码**:
```python
import akshare as ak

stock_a_ttm_lyr_df = ak.stock_a_ttm_lyr()
print(stock_a_ttm_lyr_df)
```

**标签**: stock, lyr, ttm, 股票数据

---

#### ak.stock_a_all_pb

- **描述**: 乐咕乐股-A 股等权重与中位数市净率
- **数据源**: https://www.legulegu.com/stockdata/all-pb
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `date` (object): 日期
- `middlePB` (float64): 全部A股市净率中位数
- `equalWeightAveragePB` (float64): 全部A股市净率等权平均
- `close` (float64): 上证指数
- `quantileInAllHistoryMiddlePB` (float64): 当前市净率中位数在历史数据上的分位数
- `quantileInRecent10YearsMiddlePB` (float64): 当前市净率中位数在最近10年数据上的分位数
- `quantileInAllHistoryEqualWeightAveragePB` (float64): 当前市净率等权平均在历史数据上的分位数
- `quantileInRecent10YearsEqualWeightAveragePB` (float64): 当前市净率等权平均在最近10年数据上的分位数

**示例代码**:
```python
import akshare as ak

stock_a_all_pb_df = ak.stock_a_all_pb()
print(stock_a_all_pb_df)
```

**标签**: all, stock, pb, 股票数据

---

#### ak.stock_market_pe_lg

- **描述**: 乐咕乐股-主板市盈率
- **数据源**: https://legulegu.com/stockdata/shanghaiPE
- **使用限制**: 单次获取指定 symbol 的所有数据

**输入参数**:
- `symbol` (str)*: symbol="上证"; choice of {"上证", "深证", "创业板", "科创版"}

**输出字段**:
- `日期` (object): -
- `指数` (float64): -
- `平均市盈率` (float64): -

**示例代码**:
```python
import akshare as ak

stock_market_pe_lg_df = ak.stock_market_pe_lg(symbol="上证")
print(stock_market_pe_lg_df)
```

**标签**: lg, stock, market, 股票数据, pe

---

#### ak.stock_index_pe_lg

- **描述**: 乐咕乐股-指数市盈率
- **数据源**: https://legulegu.com/stockdata/sz50-ttm-lyr
- **使用限制**: 单次获取指定 symbol 的所有数据

**输入参数**:
- `symbol` (str)*: symbol="上证50"; choice of {"上证50", "沪深300", "上证380", "创业板50", "中证500", "上证180", "深证红利", "深证100", "中证1000", "上证红利", "中证100", "中证800"}

**输出字段**:
- `日期` (object): -
- `指数` (float64): -
- `等权静态市盈率` (float64): -
- `静态市盈率` (float64): -
- `静态市盈率中位数` (float64): -
- `等权滚动市盈率` (float64): -
- `滚动市盈率` (float64): -
- `滚动市盈率中位数` (float64): -

**示例代码**:
```python
import akshare as ak

stock_index_pe_lg_df = ak.stock_index_pe_lg(symbol="上证50")
print(stock_index_pe_lg_df)
```

**标签**: lg, stock, index, 指数, 股票数据, pe

---

#### ak.stock_market_pb_lg

- **描述**: 乐咕乐股-主板市净率
- **数据源**: https://legulegu.com/stockdata/shanghaiPB
- **使用限制**: 单次获取指定 symbol 的所有数据

**输入参数**:
- `symbol` (str)*: symbol="上证"; choice of {"上证", "深证", "创业板", "科创版"}

**输出字段**:
- `日期` (object): -
- `指数` (float64): -
- `市净率` (float64): -
- `等权市净率` (float64): -
- `市净率中位数` (float64): -

**示例代码**:
```python
import akshare as ak

stock_market_pb_lg_df = ak.stock_market_pb_lg(symbol="上证")
print(stock_market_pb_lg_df)
```

**标签**: lg, stock, pb, market, 股票数据

---

#### ak.stock_index_pb_lg

- **描述**: 乐咕乐股-指数市净率
- **数据源**: https://legulegu.com/stockdata/sz50-pb
- **使用限制**: 单次获取指定 symbol 的所有数据

**输入参数**:
- `symbol` (str)*: symbol="上证50"; choice of {"上证50", "沪深300", "上证380", "创业板50", "中证500", "上证180", "深证红利", "深证100", "中证1000", "上证红利", "中证100", "中证800"}

**输出字段**:
- `日期` (object): -
- `指数` (float64): -
- `市净率` (float64): -
- `等权市净率` (float64): -
- `市净率中位数` (float64): -

**示例代码**:
```python
import akshare as ak

stock_index_pb_lg_df = ak.stock_index_pb_lg(symbol="上证50")
print(stock_index_pb_lg_df)
```

**标签**: lg, stock, index, 指数, pb, 股票数据

---

#### ak.stock_zh_valuation_baidu

- **描述**: 百度股市通-A 股-财务报表-估值数据
- **数据源**: https://gushitong.baidu.com/stock/ab-002044
- **使用限制**: 单次获取指定 symbol 和 indicator 的所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="002044"; A 股代码
- `indicator` (str)*: indicator="总市值"; choice of {"总市值", "市盈率(TTM)", "市盈率(静)", "市净率", "市现率"}
- `period` (str)*: period="近一年"; choice of {"近一年", "近三年", "近五年", "近十年", "全部"}

**输出字段**:
- `date` (object): -
- `value` (float64): -

**示例代码**:
```python
import akshare as ak

stock_zh_valuation_baidu_df = ak.stock_zh_valuation_baidu(symbol="002044", indicator="总市值", period="近一年")
print(stock_zh_valuation_baidu_df)
```

**标签**: zh, valuation, stock, baidu, 股票数据

---

#### ak.stock_value_em

- **描述**: 东方财富网-数据中心-估值分析-每日互动-每日互动-估值分析
- **数据源**: https://data.eastmoney.com/gzfx/detail/300766.html
- **使用限制**: 单次获取指定 symbol 的所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="002044"; A 股代码

**输出字段**:
- `数据日期` (object): -
- `当日收盘价` (float64): 注意单位: 元
- `当日涨跌幅` (float64): 注意单位: %
- `总市值` (float64): 注意单位: 元
- `流通市值` (float64): 注意单位: 元
- `总股本` (float64): 注意单位: 股
- `流通股本` (float64): -
- `PE(TTM)` (float64): -
- `PE(静)` (float64): -
- `市净率` (float64): -
- `PEG值` (float64): -
- `市现率` (float64): -
- `市销率` (float64): -

**示例代码**:
```python
import akshare as ak

stock_value_em_df = ak.stock_value_em(symbol="300766")
print(stock_value_em_df)
```

**标签**: stock, em, 股票数据, value

---

#### ak.stock_zh_vote_baidu

- **描述**: 百度股市通- A 股或指数-股评-投票
- **数据源**: https://gushitong.baidu.com/index/ab-000001
- **使用限制**: 单次获取指定 symbol 和 indicator 的所有数据

**输入参数**:
- `symbol` (str)*: symbol="000001"; A 股股票或指数代码
- `indicator` (str)*: indicator="指数"; choice of {"指数", "股票"}

**输出字段**:
- `周期` (object): -
- `看涨` (object): -
- `看跌` (object): -
- `看涨比例` (object): -
- `看跌比例` (object): -

**示例代码**:
```python
import akshare as ak

stock_zh_vote_baidu_df = ak.stock_zh_vote_baidu(symbol="000001", indicator="指数")
print(stock_zh_vote_baidu_df)
```

**标签**: zh, stock, baidu, 指数, 股票数据, vote

---

#### ak.stock_hk_indicator_eniu

- **描述**: 亿牛网-港股个股指标: 市盈率, 市净率, 股息率, ROE, 市值
- **数据源**: https://eniu.com/gu/hk01093/roe
- **使用限制**: 单次获取指定 symbol 和 indicator 的所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="hk01093"; 可通过调用 **ak.stock_hk_indicator_eniu(symbol="hk01093", indicator="港股")** 获取股票代码
- `indicator` (str)*: indicator="市盈率"; choice of {"港股", "市盈率", "市净率", "股息率", "ROE", "市值"}

**输出字段**:
- `-` (-): 根据 indicator 而异

**示例代码**:
```python
import akshare as ak

stock_hk_indicator_eniu_df = ak.stock_hk_indicator_eniu(symbol="hk01093", indicator="市净率")
print(stock_hk_indicator_eniu_df)
```

**标签**: indicator, stock, hk, eniu, 股票数据

---

#### ak.stock_hk_valuation_baidu

- **描述**: 百度股市通-港股-财务报表-估值数据
- **数据源**: https://gushitong.baidu.com/stock/hk-06969
- **使用限制**: 单次获取指定 symbol 的指定 indicator 的特定 period 的历史数据

**输入参数**:
- `symbol` (str)*: symbol="02358"; 港股代码
- `indicator` (str)*: indicator="总市值"; choice of {"总市值", "市盈率(TTM)", "市盈率(静)", "市净率", "市现率"}
- `period` (str)*: period="近一年"; choice of {"近一年", "近三年", "全部"}

**输出字段**:
- `date` (object): -
- `value` (float64): -

**示例代码**:
```python
import akshare as ak

stock_hk_valuation_baidu_df = ak.stock_hk_valuation_baidu(symbol="06969", indicator="总市值", period="近一年")
print(stock_hk_valuation_baidu_df)
```

**标签**: valuation, stock, baidu, hk, 股票数据

---

#### ak.stock_a_high_low_statistics

- **描述**: 不同市场的创新高和新低的股票数量
- **数据源**: https://www.legulegu.com/stockdata/high-low-statistics
- **使用限制**: 单次获取指定 market 的近两年的历史数据

**输入参数**:
- `symbol` (str)*: symbol="all"; {"all": "全部A股", "sz50": "上证50", "hs300": "沪深300", "zz500": "中证500"}

**输出字段**:
- `date` (object): 交易日
- `close` (float64): 相关指数收盘价
- `high20` (int64): 20日新高
- `low20` (int64): 20日新低
- `high60` (int64): 60日新高
- `low60` (int64): 60日新低
- `high120` (int64): 120日新高
- `low120` (int64): 120日新低

**示例代码**:
```python
import akshare as ak

stock_a_high_low_statistics_df = ak.stock_a_high_low_statistics(symbol="all")
print(stock_a_high_low_statistics_df)
```

**标签**: stock, low, 股票数据, high, statistics, 股票

---

#### ak.stock_a_below_net_asset_statistics

- **描述**: 乐咕乐股-A 股破净股统计数据
- **数据源**: https://www.legulegu.com/stockdata/below-net-asset-statistics
- **使用限制**: 单次获取指定 symbol 的所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="全部A股"; choice of {"全部A股", "沪深300", "上证50", "中证500"}

**输出字段**:
- `date` (object): 交易日
- `below_net_asset` (float64): 破净股家数
- `total_company` (float64): 总公司数
- `below_net_asset_ratio` (float64): 破净股比率

**示例代码**:
```python
import akshare as ak

stock_a_below_net_asset_statistics_df = ak.stock_a_below_net_asset_statistics(symbol="全部A股")
print(stock_a_below_net_asset_statistics_df)
```

**标签**: below, stock, net, 股票数据, statistics, asset

---

#### ak.stock_report_fund_hold

- **描述**: 东方财富网-数据中心-主力数据-基金持仓
- **数据源**: http://data.eastmoney.com/zlsj/2020-06-30-1-2.html
- **使用限制**: 单次返回指定 symbol 和 date 的所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="基金持仓"; choice of {"基金持仓", "QFII持仓", "社保持仓", "券商持仓", "保险持仓", "信托持仓"}
- `date` (str)*: date="20200630"; 财报发布日期, xxxx-03-31, xxxx-06-30, xxxx-09-30, xxxx-12-31

**输出字段**:
- `序号` (int64): -
- `股票代码` (object): -
- `股票简称` (object): -
- `持有基金家数` (int64): 注意单位: 家
- `持股总数` (int64): 注意单位: 股
- `持股市值` (float64): 注意单位: 元
- `持股变化` (object): -
- `持股变动数值` (int64): 注意单位: 股
- `持股变动比例` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_report_fund_hold_df = ak.stock_report_fund_hold(symbol="基金持仓", date="20200630")
print(stock_report_fund_hold_df)
```

**标签**: report, 基金, stock, hold, 股票数据, fund

---

#### ak.stock_report_fund_hold_detail

- **描述**: 东方财富网-数据中心-主力数据-基金持仓-基金持仓明细表
- **数据源**: http://data.eastmoney.com/zlsj/ccjj/2020-12-31-008286.html
- **使用限制**: 单次返回指定 symbol 和 date 的所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="005827"; 基金代码
- `date` (str)*: date="20200630"; 财报发布日期, xxxx-03-31, xxxx-06-30, xxxx-09-30, xxxx-12-31

**输出字段**:
- `序号` (int64): -
- `股票代码` (object): -
- `股票简称` (object): -
- `持股数` (int64): 注意单位: 股
- `持股市值` (float64): 注意单位: 元
- `占总股本比例` (float64): 注意单位: %
- `占流通股本比例` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_report_fund_hold_detail_df = ak.stock_report_fund_hold_detail(symbol="005827", date="20201231")
print(stock_report_fund_hold_detail_df)
```

**标签**: report, 基金, stock, hold, 股票数据, fund, detail

---

#### ak.stock_lhb_detail_em

- **描述**: 东方财富网-数据中心-龙虎榜单-龙虎榜详情
- **数据源**: https://data.eastmoney.com/stock/tradedetail.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `start_date` (str)*: start_date="20220314"
- `end_date` (str)*: end_date="20220315"

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `上榜日` (object): -
- `解读` (object): -
- `收盘价` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `龙虎榜净买额` (float64): 注意单位: 元
- `龙虎榜买入额` (float64): 注意单位: 元
- `龙虎榜卖出额` (float64): 注意单位: 元
- `龙虎榜成交额` (float64): 注意单位: 元
- `市场总成交额` (int64): 注意单位: 元
- `净买额占总成交比` (float64): 注意单位: %
- `成交额占总成交比` (float64): 注意单位: %
- `换手率` (float64): 注意单位: %
- `流通市值` (float64): 注意单位: 元
- `上榜原因` (object): -
- `上榜后1日` (float64): 注意单位: %
- `上榜后2日` (float64): 注意单位: %
- `上榜后5日` (float64): 注意单位: %
- `上榜后10日` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_lhb_detail_em_df = ak.stock_lhb_detail_em(start_date="20230403", end_date="20230417")
print(stock_lhb_detail_em_df)
```

**标签**: detail, stock, lhb, 股票数据, em

---

#### ak.stock_lhb_stock_statistic_em

- **描述**: 东方财富网-数据中心-龙虎榜单-个股上榜统计
- **数据源**: https://data.eastmoney.com/stock/tradedetail.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="近一月"; choice of {"近一月", "近三月", "近六月", "近一年"}

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最近上榜日` (object): -
- `收盘价` (float64): -
- `涨跌幅` (float64): -
- `上榜次数` (int64): -
- `龙虎榜净买额` (float64): -
- `龙虎榜买入额` (float64): -
- `龙虎榜卖出额` (float64): -
- `龙虎榜总成交额` (float64): -
- `买方机构次数` (int64): -
- `卖方机构次数` (int64): -
- `机构买入净额` (float64): -
- `机构买入总额` (float64): -
- `机构卖出总额` (float64): -
- `近1个月涨跌幅` (float64): -
- `近3个月涨跌幅` (float64): -
- `近6个月涨跌幅` (float64): -
- `近1年涨跌幅` (float64): -

**示例代码**:
```python
import akshare as ak

stock_lhb_stock_statistic_em_df = ak.stock_lhb_stock_statistic_em(symbol="近一月")
print(stock_lhb_stock_statistic_em_df)
```

**标签**: stock, statistic, lhb, 股票数据, em

---

#### ak.stock_lhb_jgmmtj_em

- **描述**: 东方财富网-数据中心-龙虎榜单-机构买卖每日统计
- **数据源**: https://data.eastmoney.com/stock/jgmmtj.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `start_date` (str)*: start_date="20240417"
- `end_date` (str)*: end_date="20240430"

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `收盘价` (float64): -
- `涨跌幅` (float64): -
- `买方机构数` (float64): -
- `卖方机构数` (float64): -
- `机构买入总额` (float64): 注意单位: 元
- `机构卖出总额` (float64): 注意单位: 元
- `机构买入净额` (float64): 注意单位: 元
- `市场总成交额` (float64): 注意单位: 元
- `机构净买额占总成交额比` (float64): -
- `换手率` (float64): -
- `流通市值` (float64): 注意单位: 亿元
- `上榜原因` (object): -
- `上榜日期` (object): -

**示例代码**:
```python
import akshare as ak

stock_lhb_jgmmtj_em_df = ak.stock_lhb_jgmmtj_em(start_date="20240417", end_date="20240430")
print(stock_lhb_jgmmtj_em_df)
```

**标签**: stock, jgmmtj, lhb, 股票数据, em

---

#### ak.stock_lhb_jgstatistic_em

- **描述**: 东方财富网-数据中心-龙虎榜单-机构席位追踪
- **数据源**: https://data.eastmoney.com/stock/jgstatistic.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="近一月"; choice of {"近一月", "近三月", "近六月", "近一年"}

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `收盘价` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `龙虎榜成交金额` (float64): 注意单位: 元
- `上榜次数` (int64): -
- `机构买入额` (float64): 注意单位: 元
- `机构买入次数` (int64): -
- `机构卖出额` (float64): 注意单位: 元
- `机构卖出次数` (int64): -
- `机构净买额` (float64): 注意单位: 元
- `近1个月涨跌幅` (float64): 注意单位: %
- `近3个月涨跌幅` (float64): 注意单位: %
- `近6个月涨跌幅` (float64): 注意单位: %
- `近1年涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_lhb_jgstatistic_em_df = ak.stock_lhb_jgstatistic_em(symbol="近一月")
print(stock_lhb_jgstatistic_em_df)
```

**标签**: stock, jgstatistic, lhb, 股票数据, em

---

#### ak.stock_lhb_hyyyb_em

- **描述**: 东方财富网-数据中心-龙虎榜单-每日活跃营业部
- **数据源**: https://data.eastmoney.com/stock/hyyyb.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `start_date` (str)*: start_date="20220311"
- `end_date` (str)*: end_date="20220315"

**输出字段**:
- `序号` (int64): -
- `营业部名称` (object): -
- `上榜日` (object): -
- `买入个股数` (float64): -
- `卖出个股数` (float64): -
- `买入总金额` (float64): 注意单位: 元
- `卖出总金额` (float64): 注意单位: 元
- `总买卖净额` (float64): 注意单位: 元
- `买入股票` (object): -

**示例代码**:
```python
import akshare as ak

stock_lhb_hyyyb_em_df = ak.stock_lhb_hyyyb_em(start_date="20220324", end_date="20220324")
print(stock_lhb_hyyyb_em_df)
```

**标签**: hyyyb, stock, lhb, 股票数据, em

---

#### ak.stock_lhb_yyb_detail_em

- **描述**: 东方财富网-数据中心-龙虎榜单-营业部历史交易明细-营业部交易明细
- **数据源**: https://data.eastmoney.com/stock/lhb/yyb/10188715.html
- **使用限制**: 单次返回指定营业部的所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="10026729"; 营业部代码, 通过 ak.stock_lhb_hyyyb_em() 接口获取

**输出字段**:
- `序号` (int64): -
- `营业部代码` (object): -
- `营业部名称` (object): -
- `营业部简称` (object): -
- `交易日期` (object): -
- `股票代码` (object): -
- `股票名称` (object): -
- `涨跌幅` (float64): 注意单位: %
- `买入金额` (float64): 注意单位: 元
- `卖出金额` (float64): 注意单位: 元
- `净额` (float64): 注意单位: 元
- `上榜原因` (object): -
- `1日后涨跌幅` (float64): 注意单位: %
- `2日后涨跌幅` (float64): 注意单位: %
- `3日后涨跌幅` (float64): 注意单位: %
- `5日后涨跌幅` (float64): 注意单位: %
- `10日后涨跌幅` (float64): 注意单位: %
- `20日后涨跌幅` (float64): 注意单位: %
- `30日后涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_lhb_yyb_detail_em_df = ak.stock_lhb_yyb_detail_em(symbol="10188715")
print(stock_lhb_yyb_detail_em_df)
```

**标签**: em, stock, lhb, 股票数据, 历史, detail, yyb

---

#### ak.stock_lhb_yybph_em

- **描述**: 东方财富网-数据中心-龙虎榜单-营业部排行
- **数据源**: https://data.eastmoney.com/stock/yybph.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="近一月"; choice of {"近一月", "近三月", "近六月", "近一年"}

**输出字段**:
- `序号` (int64): -
- `营业部名称` (object): -
- `上榜后1天-买入次数` (int64): -
- `上榜后1天-平均涨幅` (float64): 注意单位: %
- `上榜后1天-上涨概率` (float64): 注意单位: %
- `上榜后2天-买入次数` (int64): -
- `上榜后2天-平均涨幅` (float64): 注意单位: %
- `上榜后2天-上涨概率` (float64): 注意单位: %
- `上榜后3天-买入次数` (int64): -
- `上榜后3天-平均涨幅` (float64): 注意单位: %
- `上榜后3天-上涨概率` (float64): 注意单位: %
- `上榜后4天-买入次数` (int64): -
- `上榜后4天-平均涨幅` (float64): 注意单位: %
- `上榜后4天-上涨概率` (float64): 注意单位: %
- `上榜后10天-买入次数` (int64): -
- `上榜后10天-平均涨幅` (float64): 注意单位: %
- `上榜后10天-上涨概率` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_lhb_yybph_em_df = ak.stock_lhb_yybph_em(symbol="近一月")
print(stock_lhb_yybph_em_df)
```

**标签**: stock, yybph, lhb, 股票数据, em

---

#### ak.stock_lhb_traderstatistic_em

- **描述**: 东方财富网-数据中心-龙虎榜单-营业部统计
- **数据源**: https://data.eastmoney.com/stock/traderstatistic.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="近一月"; choice of {"近一月", "近三月", "近六月", "近一年"}

**输出字段**:
- `序号` (int64): -
- `营业部名称` (object): -
- `龙虎榜成交金额` (float64): -
- `上榜次数` (int64): -
- `买入额` (float64): 注意单位: 元
- `买入次数` (int64): -
- `卖出额` (float64): 注意单位: 元
- `卖出次数` (int64): -

**示例代码**:
```python
import akshare as ak

stock_lhb_traderstatistic_em_df = ak.stock_lhb_traderstatistic_em(symbol="近一月")
print(stock_lhb_traderstatistic_em_df)
```

**标签**: traderstatistic, stock, lhb, 股票数据, em

---

#### ak.stock_lhb_stock_detail_em

- **描述**: 东方财富网-数据中心-龙虎榜单-个股龙虎榜详情
- **数据源**: https://data.eastmoney.com/stock/lhb/600077.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="600077";
- `date` (str)*: date="20220310"; 需要通过 ak.stock_lhb_stock_detail_date_em(symbol="600077") 接口获取相应股票的有龙虎榜详情数据的日期
- `flag` (str)*: flag="卖出";  choice of {"买入", "卖出"}

**输出字段**:
- `序号` (int64): -
- `交易营业部名称` (object): -
- `买入金额` (float64): -
- `买入金额-占总成交比例` (float64): -
- `卖出金额-占总成交比例` (float64): -
- `净额` (float64): -
- `类型` (object): 该字段主要处理多种龙虎榜标准问题

**示例代码**:
```python
import akshare as ak

stock_lhb_stock_detail_em_df = ak.stock_lhb_stock_detail_em(symbol="600077", date="20070416", flag="买入")
print(stock_lhb_stock_detail_em_df)
```

**标签**: detail, stock, lhb, 股票数据, em

---

#### ak.stock_lh_yyb_most

- **描述**: 龙虎榜-营业部排行-上榜次数最多
- **数据源**: https://data.10jqka.com.cn/market/longhu/
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `营业部名称` (object): -
- `上榜次数` (int64): -
- `合计动用资金` (object): -
- `年内上榜次数` (int64): -
- `年内买入股票只数` (int64): -
- `年内3日跟买成功率` (object): -

**示例代码**:
```python
import akshare as ak

stock_lh_yyb_most_df = ak.stock_lh_yyb_most()
print(stock_lh_yyb_most_df)
```

**标签**: stock, most, lh, 股票数据, yyb

---

#### ak.stock_lh_yyb_capital

- **描述**: 龙虎榜-营业部排行-资金实力最强
- **数据源**: https://data.10jqka.com.cn/market/longhu/
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `营业部名称` (object): -
- `今日最高操作` (int64): -
- `今日最高金额` (object): -
- `今日最高买入金额` (object): -
- `累计参与金额` (object): -
- `累计买入金额` (object): -

**示例代码**:
```python
import akshare as ak

stock_lh_yyb_capital_df = ak.stock_lh_yyb_capital()
print(stock_lh_yyb_capital_df)
```

**标签**: stock, capital, lh, 股票数据, yyb

---

#### ak.stock_lh_yyb_control

- **描述**: 龙虎榜-营业部排行-抱团操作实力
- **数据源**: https://data.10jqka.com.cn/market/longhu/
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `营业部名称` (object): -
- `携手营业部家数` (int64): -
- `年内最佳携手对象` (object): -
- `年内最佳携手股票数` (int64): -
- `年内最佳携手成功率` (object): -

**示例代码**:
```python
import akshare as ak

stock_lh_yyb_control_df = ak.stock_lh_yyb_control()
print(stock_lh_yyb_control_df)
```

**标签**: stock, control, lh, 股票数据, yyb

---

#### ak.stock_lhb_detail_daily_sina

- **描述**: 新浪财经-龙虎榜-每日详情
- **数据源**: https://vip.stock.finance.sina.com.cn/q/go.php/vInvestConsult/kind/lhb/index.phtml
- **使用限制**: 单次返回指定 date 的所有数据

**输入参数**:
- `date` (str)*: date="20240222"; 交易日

**输出字段**:
- `序号` (int64): -
- `股票代码` (object): -
- `股票名称` (object): -
- `收盘价` (float64): 注意单位: 元
- `对应值` (float64): 注意单位: %
- `成交量` (float64): 注意单位: 万股
- `成交额` (float64): 注意单位: 万元
- `指标` (object): 注意单位: 万元

**示例代码**:
```python
import akshare as ak

stock_lhb_detail_daily_sina_df = ak.stock_lhb_detail_daily_sina(date="20240222")
print(stock_lhb_detail_daily_sina_df)
```

**标签**: stock, lhb, daily, 股票数据, sina, detail

---

#### ak.stock_lhb_ggtj_sina

- **描述**: 新浪财经-龙虎榜-个股上榜统计
- **数据源**: https://vip.stock.finance.sina.com.cn/q/go.php/vLHBData/kind/ggtj/index.phtml
- **使用限制**: 单次返回指定 symbol 的所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="5"; choice of {"5": 最近 5 天; "10": 最近 10 天; "30": 最近 30 天; "60": 最近 60 天;}

**输出字段**:
- `股票代码` (object): -
- `股票名称` (object): -
- `上榜次数` (int64): -
- `累积购买额` (float64): 注意单位: 万
- `累积卖出额` (float64): 注意单位: 万
- `净额` (float64): 注意单位: 万
- `买入席位数` (int64): -
- `卖出席位数` (int64): -

**示例代码**:
```python
import akshare as ak

stock_lhb_ggtj_sina_df = ak.stock_lhb_ggtj_sina(symbol="5")
print(stock_lhb_ggtj_sina_df)
```

**标签**: ggtj, stock, lhb, 股票数据, sina

---

#### ak.stock_lhb_yytj_sina

- **描述**: 新浪财经-龙虎榜-营业上榜统计
- **数据源**: https://vip.stock.finance.sina.com.cn/q/go.php/vLHBData/kind/yytj/index.phtml
- **使用限制**: 单次返回指定 symbol 的所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="5"; choice of {"5": 最近 5 天; "10": 最近 10 天; "30": 最近 30 天; "60": 最近 60 天;}

**输出字段**:
- `营业部名称` (object): -
- `上榜次数` (int64): -
- `累积购买额` (float64): 注意单位: 万
- `买入席位数` (int64): -
- `累积卖出额` (float64): 注意单位: 万
- `卖出席位数` (int64): -
- `买入前三股票` (object): -

**示例代码**:
```python
import akshare as ak

stock_lhb_yytj_sina_df = ak.stock_lhb_yytj_sina(symbol="5")
print(stock_lhb_yytj_sina_df)
```

**标签**: stock, yytj, lhb, 股票数据, sina

---

#### ak.stock_lhb_jgzz_sina

- **描述**: 新浪财经-龙虎榜-机构席位追踪
- **数据源**: https://vip.stock.finance.sina.com.cn/q/go.php/vLHBData/kind/jgzz/index.phtml
- **使用限制**: 单次返回指定 symbol 的所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="5"; choice of {"5": 最近 5 天; "10": 最近 10 天; "30": 最近 30 天; "60": 最近 60 天;}

**输出字段**:
- `股票代码` (object): -
- `股票名称` (object): -
- `累积买入额` (float64): 注意单位: 万
- `买入次数` (float64): -
- `累积卖出额` (float64): 注意单位: 万
- `卖出次数` (float64): -
- `净额` (float64): 注意单位: 万

**示例代码**:
```python
import akshare as ak

stock_lhb_jgzz_sina_df = ak.stock_lhb_jgzz_sina(symbol="5")
print(stock_lhb_jgzz_sina_df)
```

**标签**: stock, lhb, 股票数据, sina, jgzz

---

#### ak.stock_lhb_jgmx_sina

- **描述**: 新浪财经-龙虎榜-机构席位成交明细
- **数据源**: https://vip.stock.finance.sina.com.cn/q/go.php/vLHBData/kind/jgzz/index.phtml
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `股票代码` (object): -
- `股票名称` (object): -
- `交易日期` (object): -
- `机构席位买入额` (float64): 注意单位: 万
- `机构席位卖出额` (float64): 注意单位: 万
- `类型` (object): -

**示例代码**:
```python
import akshare as ak

stock_lhb_jgmx_sina_df = ak.stock_lhb_jgmx_sina()
print(stock_lhb_jgmx_sina_df)
```

**标签**: stock, jgmx, lhb, 股票数据, sina

---

#### ak.stock_ipo_declare

- **描述**: 东方财富网-数据中心-新股申购-首发申报信息-首发申报企业信息
- **数据源**: https://data.eastmoney.com/xg/xg/sbqy.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `申报企业` (object): -
- `拟上市地` (object): -
- `保荐机构` (object): -
- `会计师事务所` (object): -
- `律师事务所` (object): -
- `备注` (object): -

**示例代码**:
```python
import akshare as ak

stock_ipo_declare_df = ak.stock_ipo_declare()
print(stock_ipo_declare_df)
```

**标签**: ipo, stock, declare, 股票数据

---

#### ak.stock_register_kcb

- **描述**: 东方财富网-数据中心-新股数据-IPO审核信息-科创板
- **数据源**: https://data.eastmoney.com/xg/ipo/
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `发行人全称` (object): -
- `审核状态` (object): -
- `注册地` (object): -
- `证监会行业` (object): -
- `保荐机构` (object): -
- `律师事务所` (object): -
- `会计师事务所` (object): -
- `更新日期` (object): -
- `受理日期` (object): -
- `拟上市地点` (object): -
- `招股说明书` (object): -

**示例代码**:
```python
import akshare as ak

stock_register_kcb_df = ak.stock_register_kcb()
print(stock_register_kcb_df)
```

**标签**: register, stock, kcb, 股票数据

---

#### ak.stock_register_cyb

- **描述**: 东方财富网-数据中心-新股数据-IPO审核信息-创业板
- **数据源**: https://data.eastmoney.com/xg/ipo/
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int32): -
- `发行人全称` (object): -
- `审核状态` (object): -
- `注册地` (object): -
- `证监会行业` (object): -
- `保荐机构` (object): -
- `律师事务所` (object): -
- `会计师事务所` (object): -
- `更新日期` (object): -
- `受理日期` (object): -
- `拟上市地点` (object): -
- `招股说明书` (object): -

**示例代码**:
```python
import akshare as ak

stock_register_cyb_df = ak.stock_register_cyb()
print(stock_register_cyb_df)
```

**标签**: register, stock, cyb, 股票数据

---

#### ak.stock_register_sh

- **描述**: 东方财富网-数据中心-新股数据-IPO审核信息-上海主板
- **数据源**: https://data.eastmoney.com/xg/ipo/
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int32): -
- `发行人全称` (object): -
- `审核状态` (object): -
- `注册地` (object): -
- `证监会行业` (object): -
- `保荐机构` (object): -
- `律师事务所` (object): -
- `会计师事务所` (object): -
- `更新日期` (object): -
- `受理日期` (object): -
- `拟上市地点` (object): -
- `招股说明书` (object): -

**示例代码**:
```python
import akshare as ak

stock_register_sh_df = ak.stock_register_sh()
print(stock_register_sh_df)
```

**标签**: register, stock, 股票数据, sh

---

#### ak.stock_register_sz

- **描述**: 东方财富网-数据中心-新股数据-IPO审核信息-深圳主板
- **数据源**: https://data.eastmoney.com/xg/ipo/
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int32): -
- `发行人全称` (object): -
- `审核状态` (object): -
- `注册地` (object): -
- `证监会行业` (object): -
- `保荐机构` (object): -
- `律师事务所` (object): -
- `会计师事务所` (object): -
- `更新日期` (object): -
- `受理日期` (object): -
- `拟上市地点` (object): -
- `招股说明书` (object): -

**示例代码**:
```python
import akshare as ak

stock_register_sz_df = ak.stock_register_sz()
print(stock_register_sz_df)
```

**标签**: register, stock, sz, 股票数据

---

#### ak.stock_register_bj

- **描述**: 东方财富网-数据中心-新股数据-IPO审核信息-北交所
- **数据源**: https://data.eastmoney.com/xg/ipo/
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int32): -
- `发行人全称` (object): -
- `审核状态` (object): -
- `注册地` (object): -
- `证监会行业` (object): -
- `保荐机构` (object): -
- `律师事务所` (object): -
- `会计师事务所` (object): -
- `更新日期` (object): -
- `受理日期` (object): -
- `拟上市地点` (object): -
- `招股说明书` (object): -

**示例代码**:
```python
import akshare as ak

stock_register_bj_df = ak.stock_register_bj()
print(stock_register_bj_df)
```

**标签**: bj, register, stock, 股票数据

---

#### ak.stock_register_db

- **描述**: 东方财富网-数据中心-新股数据-注册制审核-达标企业
- **数据源**: https://data.eastmoney.com/xg/cyb/
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int32): -
- `企业名称` (object): -
- `经营范围` (object): -
- `近三年营业收入-2019` (float64): 注意单位: 元
- `近三年净利润-2019` (float64): 注意单位: 元
- `近三年研发费用-2019` (object): 注意单位: 元
- `近三年营业收入-2018` (float64): 注意单位: 元
- `近三年净利润-2018` (float64): 注意单位: 元
- `近三年研发费用-2018` (object): 注意单位: 元
- `近三年营业收入-2017` (object): 注意单位: 元
- `近三年净利润-2017` (object): 注意单位: 元
- `近三年研发费用-2017` (object): 注意单位: 元
- `近两年累计净利润` (float64): 注意单位: 元

**示例代码**:
```python
import akshare as ak

stock_register_db_df = ak.stock_register_db()
print(stock_register_db_df)
```

**标签**: register, stock, db, 股票数据

---

#### ak.stock_qbzf_em

- **描述**: 东方财富网-数据中心-新股数据-增发-全部增发
- **数据源**: https://data.eastmoney.com/other/gkzf.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `股票代码` (object): -
- `股票简称` (object): -
- `增发代码` (object): -
- `发行方式` (object): -
- `发行总数` (int64): 注意单位: 股
- `网上发行` (object): 注意单位: 股
- `发行价格` (float64): -
- `最新价` (float64): -
- `发行日期` (object): -
- `增发上市日期` (object): -
- `锁定期` (object): -

**示例代码**:
```python
import akshare as ak

stock_qbzf_em_df = ak.stock_qbzf_em()
print(stock_qbzf_em_df)
```

**标签**: stock, em, 股票数据, qbzf

---

#### ak.stock_pg_em

- **描述**: 东方财富网-数据中心-新股数据-配股
- **数据源**: https://data.eastmoney.com/xg/pg/
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `股票代码` (object): -
- `股票简称` (object): -
- `配售代码` (object): -
- `配股数量` (int64): 注意单位: 股
- `配股比例` (object): -
- `配股价` (float64): -
- `最新价` (float64): -
- `配股前总股本` (int64): 注意单位: 股
- `配股后总股本` (int64): 注意单位: 股
- `股权登记日` (object): -
- `缴款起始日期` (object): -
- `缴款截止日期` (object): -
- `上市日` (object): -

**示例代码**:
```python
import akshare as ak

stock_pg_em_df = ak.stock_pg_em()
print(stock_pg_em_df)
```

**标签**: stock, pg, em, 股票数据

---

#### ak.stock_repurchase_em

- **描述**: 东方财富网-数据中心-股票回购-股票回购数据
- **数据源**: https://data.eastmoney.com/gphg/hglist.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `股票代码` (object): -
- `股票简称` (object): -
- `最新价` (float64): -
- `计划回购价格区间` (float64): 注意单位: 元
- `计划回购数量区间-下限` (float64): 注意单位: 股
- `计划回购数量区间-上限` (float64): 注意单位: 股
- `占公告前一日总股本比例-下限` (float64): 注意单位: %
- `占公告前一日总股本比例-上限` (float64): 注意单位: %
- `计划回购金额区间-下限` (float64): 注意单位: 元
- `计划回购金额区间-上限` (float64): 注意单位: 元
- `回购起始时间` (object): -
- `实施进度` (object): -
- `已回购股份价格区间-下限` (float64): 注意单位: %
- `已回购股份价格区间-上限` (float64): 注意单位: %
- `已回购股份数量` (float64): 注意单位: 股
- `已回购金额` (float64): 注意单位: 元
- `最新公告日期` (object): -

**示例代码**:
```python
import akshare as ak

stock_repurchase_em_df = ak.stock_repurchase_em()
print(stock_repurchase_em_df)
```

**标签**: repurchase, em, stock, 股票数据, 股票

---

#### ak.stock_zh_a_gbjg_em

- **描述**: 东方财富-A股数据-股本结构
- **数据源**: https://emweb.securities.eastmoney.com/pc_hsf10/pages/index.html#/gbjg
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="603392.SH"

**输出字段**:
- `变更日期` (object): -
- `总股本` (int64): -
- `流通受限股份` (float64): -
- `其他内资持股(受限)` (float64): -
- `境内法人持股(受限)` (float64): -
- `境内自然人持股(受限)` (float64): -
- `已流通股份` (float64): -
- `已上市流通A股` (int64): -
- `变动原因` (object): -

**示例代码**:
```python
import akshare as ak

stock_zh_a_gbjg_em_df = ak.stock_zh_a_gbjg_em(symbol="603392.SH")
print(stock_zh_a_gbjg_em_df)
```

**标签**: zh, stock, A股, 股票数据, gbjg, em

---

#### ak.stock_dzjy_sctj

- **描述**: 东方财富网-数据中心-大宗交易-市场统计
- **数据源**: https://data.eastmoney.com/dzjy/dzjy_sctj.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `交易日期` (object): -
- `上证指数` (float64): -
- `上证指数涨跌幅` (float64): 注意单位: %
- `大宗交易成交总额` (float64): 注意单位: 元
- `溢价成交总额` (float64): 注意单位: 元
- `溢价成交总额占比` (float64): 注意单位: %
- `折价成交总额` (float64): 注意单位: 元
- `折价成交总额占比` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_dzjy_sctj_df = ak.stock_dzjy_sctj()
print(stock_dzjy_sctj_df)
```

**标签**: stock, sctj, 股票数据, dzjy

---

#### ak.stock_dzjy_mrmx

- **描述**: 东方财富网-数据中心-大宗交易-每日明细
- **数据源**: https://data.eastmoney.com/dzjy/dzjy_mrmx.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `symbol` (str)*: symbol='债券'; choice of {'A股', 'B股', '基金', '债券'}
- `start_date` (str)*: start_date='20201123'; 开始日期
- `end_date` (sr)*: end_date='20201204'; 结束日期

**输出字段**:
- `序号` (int64): -
- `交易日期` (object): -
- `证券代码` (object): -
- `证券简称` (object): -
- `涨跌幅` (float64): 注意单位: %
- `收盘价` (float64): -
- `成交价` (float64): -
- `折溢率` (float64): -
- `成交量` (float64): 注意单位: 股
- `成交额` (float64): 注意单位: 元
- `成交额/流通市值` (float64): 注意单位: %
- `买方营业部` (object): -
- `卖方营业部` (object): -

**示例代码**:
```python
import akshare as ak

stock_dzjy_mrmx_df = ak.stock_dzjy_mrmx(symbol='A股', start_date='20220104', end_date='20220104')
print(stock_dzjy_mrmx_df)
```

**标签**: mrmx, stock, 股票数据, dzjy

---

#### ak.stock_dzjy_mrtj

- **描述**: 东方财富网-数据中心-大宗交易-每日统计
- **数据源**: https://data.eastmoney.com/dzjy/dzjy_mrtj.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `start_date` (str)*: start_date='20220105'; 开始日期
- `end_date` (sr)*: end_date='20220105'; 结束日期

**输出字段**:
- `序号` (int64): -
- `交易日期` (object): -
- `证券代码` (object): -
- `证券简称` (object): -
- `涨跌幅` (float64): 注意单位: %
- `收盘价` (float64): -
- `成交均价` (float64): -
- `折溢率` (float64): -
- `成交笔数` (int64): 
- `成交总量` (float64): 注意单位: 万股
- `成交总额` (float64): 注意单位: 万元
- `成交总额/流通市值` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_dzjy_mrtj_df = ak.stock_dzjy_mrtj(start_date='20220105', end_date='20220105')
print(stock_dzjy_mrtj_df)
```

**标签**: mrtj, stock, 股票数据, dzjy

---

#### ak.stock_dzjy_hygtj

- **描述**: 东方财富网-数据中心-大宗交易-活跃 A 股统计
- **数据源**: https://data.eastmoney.com/dzjy/dzjy_hygtj.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `symbol` (str)*: symbol='近三月'; choice of {'近一月', '近三月', '近六月', '近一年'}

**输出字段**:
- `序号` (int64): -
- `证券代码` (object): -
- `证券简称` (object): -
- `最新价` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `最近上榜日` (object): -
- `上榜次数-总计` (int64): -
- `上榜次数-溢价` (int64): -
- `上榜次数-折价` (int64): 
- `总成交额` (float64): 注意单位: 万元
- `折溢率` (float64): 注意单位: 万元
- `成交总额/流通市值` (float64): -
- `上榜日后平均涨跌幅-1日` (float64): 注意符号: %
- `上榜日后平均涨跌幅-5日` (float64): 注意符号: %
- `上榜日后平均涨跌幅-10日` (float64): 注意符号: %
- `上榜日后平均涨跌幅-20日` (float64): 注意符号: %

**示例代码**:
```python
import akshare as ak

stock_dzjy_hygtj_df = ak.stock_dzjy_hygtj(symbol='近三月')
print(stock_dzjy_hygtj_df)
```

**标签**: hygtj, stock, 股票数据, dzjy

---

#### ak.stock_dzjy_hyyybtj

- **描述**: 东方财富网-数据中心-大宗交易-活跃营业部统计
- **数据源**: https://data.eastmoney.com/dzjy/dzjy_hyyybtj.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `symbol` (str)*: symbol='近3日'; choice of {'当前交易日', '近3日', '近5日', '近10日', '近30日'}

**输出字段**:
- `序号` (int64): -
- `营业部名称` (str): -
- `最近上榜日` (object): -
- `次数总计-买入` (float64): -
- `次数总计-卖出` (float64): 注意单位: %
- `成交金额统计-买入` (float64): 注意单位: 万元
- `成交金额统计-卖出` (float64): 注意单位: 万元
- `成交金额统计-净买入额` (float64): 注意单位: 万元
- `买入的股票` (object): 

**示例代码**:
```python
import akshare as ak

stock_dzjy_hyyybtj_df = ak.stock_dzjy_hyyybtj(symbol='近3日')
print(stock_dzjy_hyyybtj_df)
```

**标签**: hyyybtj, stock, 股票数据, dzjy

---

#### ak.stock_dzjy_yybph

- **描述**: 东方财富网-数据中心-大宗交易-营业部排行
- **数据源**: https://data.eastmoney.com/dzjy/dzjy_yybph.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `symbol` (str)*: symbol='近三月'; choice of {'近一月', '近三月', '近六月', '近一年'}

**输出字段**:
- `序号` (int64): -
- `营业部名称` (object): -
- `上榜后1天-买入次数` (float64): -
- `上榜后1天-平均涨幅` (float64): 注意单位: %
- `上榜后1天-上涨概率` (float64): -
- `上榜后5天-买入次数` (float64): -
- `上榜后5天-平均涨幅` (float64): 注意单位: %
- `上榜后5天-上涨概率` (float64): -
- `上榜后10天-买入次数` (float64): -
- `上榜后10天-平均涨幅` (float64): 注意单位: %
- `上榜后10天-上涨概率` (float64): 
- `上榜后20天-买入次数` (float64): -
- `上榜后20天-平均涨幅` (float64): 注意单位: %
- `上榜后20天-上涨概率` (float64): 

**示例代码**:
```python
import akshare as ak

stock_dzjy_yybph_df = ak.stock_dzjy_yybph(symbol='近三月')
print(stock_dzjy_yybph_df)
```

**标签**: stock, yybph, 股票数据, dzjy

---

#### ak.stock_yzxdr_em

- **描述**: 东方财富网-数据中心-特色数据-一致行动人
- **数据源**: http://data.eastmoney.com/yzxdr/
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `date` (str)*: date="20200930"; 每年的季度末时间点

**输出字段**:
- `序号` (int64): -
- `股票代码` (object): -
- `股票简称` (object): -
- `一致行动人` (object): -
- `股东排名` (object): -
- `持股数量` (int64): -
- `持股比例` (float64): -
- `持股数量变动` (object): 注意单位: %
- `行业` (object): -
- `公告日期` (object): -

**示例代码**:
```python
import akshare as ak

stock_yzxdr_em_df = ak.stock_yzxdr_em(date="20210331")
print(stock_yzxdr_em_df)
```

**标签**: yzxdr, stock, em, 股票数据

---

#### ak.stock_margin_ratio_pa

- **描述**: 融资融券-标的证券名单及保证金比例查询
- **数据源**: https://stock.pingan.com/static/webinfo/margin/business.html?businessType=0
- **使用限制**: 单次返回指定交易日的所有历史数据

**输入参数**:
- `date` (str)*: date="20231013"

**输出字段**:
- `证券代码` (object): -
- `证券简称` (object): -
- `融资比例` (float64): -
- `融券比例` (float64): -

**示例代码**:
```python
import akshare as ak

stock_margin_ratio_pa_df = ak.stock_margin_ratio_pa(date="20231013")
print(stock_margin_ratio_pa_df)
```

**标签**: stock, ratio, pa, 股票数据, margin

---

#### ak.stock_margin_account_info

- **描述**: 东方财富网-数据中心-融资融券-融资融券账户统计-两融账户信息
- **数据源**: https://data.eastmoney.com/rzrq/zhtjday.html
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `融资余额` (float64): 注意单位: 亿
- `融券余额` (float64): 注意单位: 亿
- `融资买入额` (float64): 注意单位: 亿
- `融券卖出额` (float64): 注意单位: 亿
- `证券公司数量` (float64): 注意单位: 家
- `营业部数量` (float64): 注意单位: 家
- `个人投资者数量` (float64): 注意单位: 万名
- `机构投资者数量` (float64): 注意单位: 家
- `参与交易的投资者数量` (float64): 注意单位: 名
- `有融资融券负债的投资者数量` (float64): 注意单位: 名
- `担保物总价值` (float64): 注意单位: 亿
- `平均维持担保比例` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_margin_account_info_df = ak.stock_margin_account_info()
print(stock_margin_account_info_df)
```

**标签**: stock, account, info, 股票数据, margin

---

#### ak.stock_margin_sse

- **描述**: 上海证券交易所-融资融券数据-融资融券汇总数据
- **数据源**: http://www.sse.com.cn/market/othersdata/margin/sum/
- **使用限制**: 单次返回指定时间段内的所有历史数据

**输入参数**:
- `start_date` (str)*: start_date="20010106"
- `end_date` (str)*: end_date="20010106"

**输出字段**:
- `信用交易日期` (object): -
- `融资余额` (int64): 注意单位: 元
- `融资买入额` (int64): 注意单位: 元
- `融券余量` (int64): -
- `融券余量金额` (int64): 注意单位: 元
- `融券卖出量` (int64): -
- `融资融券余额` (int64): 注意单位: 元

**示例代码**:
```python
import akshare as ak

stock_margin_sse_df = ak.stock_margin_sse(start_date="20010106", end_date="20210208")
print(stock_margin_sse_df)
```

**标签**: margin, sse, stock, 股票数据

---

#### ak.stock_margin_detail_sse

- **描述**: 上海证券交易所-融资融券数据-融资融券明细数据
- **数据源**: http://www.sse.com.cn/market/othersdata/margin/detail/
- **使用限制**: 单次返回交易日的所有历史数据

**输入参数**:
- `date` (str)*: date="20210205"

**输出字段**:
- `信用交易日期` (object): -
- `标的证券代码` (object): -
- `标的证券简称` (object): -
- `融资余额` (int64): 注意单位: 元
- `融资买入额` (int64): 注意单位: 元
- `融资偿还额` (int64): 注意单位: 元
- `融券余量` (int64): -
- `融券卖出量` (int64): -
- `融券偿还量` (int64): -

**示例代码**:
```python
import akshare as ak

stock_margin_detail_sse_df = ak.stock_margin_detail_sse(date="20230922")
print(stock_margin_detail_sse_df)
```

**标签**: sse, stock, 股票数据, margin, detail

---

#### ak.stock_margin_szse

- **描述**: 深圳证券交易所-融资融券数据-融资融券汇总数据
- **数据源**: https://www.szse.cn/disclosure/margin/margin/index.html
- **使用限制**: 单次返回指定时间内的所有历史数据

**输入参数**:
- `date` (str)*: date="20240411"; 交易日期

**输出字段**:
- `融资买入额` (float64): 注意单位: 亿元
- `融资余额` (float64): 注意单位: 亿元
- `融券卖出量` (float64): 注意单位: 亿股/亿份
- `融券余量` (float64): 注意单位: 亿股/亿份
- `融券余额` (float64): 注意单位: 亿元
- `融资融券余额` (float64): 注意单位: 亿元

**示例代码**:
```python
import akshare as ak

stock_margin_sse_df = ak.stock_margin_szse(date="20240411")
print(stock_margin_sse_df)
```

**标签**: margin, stock, szse, 股票数据

---

#### ak.stock_margin_detail_szse

- **描述**: 深证证券交易所-融资融券数据-融资融券交易明细数据
- **数据源**: https://www.szse.cn/disclosure/margin/margin/index.html
- **使用限制**: 单次返回指定 date 的所有历史数据

**输入参数**:
- `date` (str)*: date="20220118"

**输出字段**:
- `证券代码` (object): -
- `证券简称` (object): -
- `融资买入额` (int64): 注意单位: 元
- `融资余额` (int64): 注意单位: 元
- `融券卖出量` (int64): 注意单位: 股/份
- `融券余量` (int64): 注意单位: 股/份
- `融券余额` (int64): 注意单位: 元
- `融资融券余额` (int64): 注意单位: 元

**示例代码**:
```python
import akshare as ak

stock_margin_detail_sse_df = ak.stock_margin_detail_szse(date="20230925")
print(stock_margin_detail_sse_df)
```

**标签**: stock, szse, 股票数据, margin, detail

---

#### ak.stock_margin_underlying_info_szse

- **描述**: 深圳证券交易所-融资融券数据-标的证券信息
- **数据源**: https://www.szse.cn/disclosure/margin/object/index.html
- **使用限制**: 单次返回交易日的所有历史数据

**输入参数**:
- `date` (str)*: date="20210205"

**输出字段**:
- `证券代码` (object): -
- `证券简称` (object): -
- `融资标的` (object): -
- `融券标的` (object): -
- `当日可融资` (object): -
- `当日可融券` (object): -
- `融券卖出价格限制` (object): -
- `涨跌幅限制` (object): -

**示例代码**:
```python
import akshare as ak

stock_margin_underlying_info_szse_df = ak.stock_margin_underlying_info_szse(date="20210727")
print(stock_margin_underlying_info_szse_df)
```

**标签**: stock, szse, info, 股票数据, margin, underlying

---

#### ak.stock_profit_forecast_em

- **描述**: 东方财富网-数据中心-研究报告-盈利预测; 该数据源网页端返回数据有异常, 本接口已修复该异常
- **数据源**: http://data.eastmoney.com/report/profitforecast.jshtml
- **使用限制**: 单次返回指定 symbol 的数据

**输入参数**:
- `symbol` (str)*: symbol="", 默认为获取全部数据; symbol="船舶制造", 则获取具体行业板块的数据; 行业板块可以通过 ak.stock_board_industry_name_em() 接口获取

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `研报数` (int64): -
- `机构投资评级(近六个月)-买入` (float64): -
- `机构投资评级(近六个月)-增持` (float64): -
- `机构投资评级(近六个月)-中性` (float64): -
- `机构投资评级(近六个月)-减持` (int64): -
- `机构投资评级(近六个月)-卖出` (int64): -
- `xxxx预测每股收益` (float64): -
- `xxxx预测每股收益` (float64): -
- `xxxx预测每股收益` (float64): -
- `xxxx预测每股收益` (float64): -

**示例代码**:
```python
import akshare as ak

stock_profit_forecast_em_df = ak.stock_profit_forecast_em()
print(stock_profit_forecast_em_df)
```

**标签**: stock, profit, 股票数据, forecast, em

---

#### ak.stock_hk_profit_forecast_et

- **描述**: 经济通-公司资料-盈利预测
- **数据源**: https://www.etnet.com.hk/www/sc/stocks/realtime/quote_profit.php?code=9999
- **使用限制**: 单次返回指定 symbol 和 indicator 的数据

**输入参数**:
- `symbol` (str)*: symbol="09999"
- `indicator` (str)*: indicator="盈利预测概览"; choice of {"评级总览", "去年度业绩表现", "综合盈利预测", "盈利预测概览"}

**输出字段**:
- `财政年度` (object): -
- `纯利/亏损` (float64): 注意单位：百万元人民币/百万港元
- `每股盈利` (float64): 注意单位：分/港仙
- `每股派息` (float64): 注意单位：分/港仙
- `证券商` (object): -
- `评级` (object): -
- `目标价` (float64): 注意单位：港元
- `更新日期` (object): -

**示例代码**:
```python
import akshare as ak

stock_hk_profit_forecast_et_df = ak.stock_hk_profit_forecast_et(symbol="09999", indicator="盈利预测概览")
print(stock_hk_profit_forecast_et_df)
```

**标签**: stock, profit, hk, et, 股票数据, forecast

---

#### ak.stock_profit_forecast_ths

- **描述**: 同花顺-盈利预测
- **数据源**: http://basic.10jqka.com.cn/new/600519/worth.html
- **使用限制**: 单次返回指定 symbol 和 indicator 的数据

**输入参数**:
- `symbol` (str)*: symbol="600519"; 股票代码
- `indicator` (str)*: indicator="预测年报每股收益"; choice of {"预测年报每股收益", "预测年报净利润", "业绩预测详表-机构", "业绩预测详表-详细指标预测"}

**输出字段**:
- `年度` (object): -
- `预测机构数` (int64): -
- `最小值` (float64): -
- `均值` (float64): -
- `最大值` (float64): -
- `行业平均数` (float64): -

**示例代码**:
```python
import akshare as ak

stock_profit_forecast_ths_df = ak.stock_profit_forecast_ths(symbol="600519", indicator="预测年报每股收益")
print(stock_profit_forecast_ths_df)
```

**标签**: ths, stock, profit, 股票数据, forecast

---

#### ak.stock_board_concept_index_ths

- **描述**: 同花顺-板块-概念板块-指数日频率数据
- **数据源**: https://q.10jqka.com.cn/gn/detail/code/301558
- **使用限制**: 单次返回所有日频指数数据

**输入参数**:
- `symbol` (str)*: symbol="阿里巴巴概念"; 可以通过调用 **ak.stock_board_concept_name_ths()** 查看同花顺的所有概念名称
- `start_date` (str)*: start_date="20200101"; 开始时间
- `end_date` (str)*: end_date="20250228"; 结束时间

**输出字段**:
- `日期` (object): -
- `开盘价` (float64): -
- `最高价` (float64): -
- `最低价` (float64): -
- `收盘价` (float64): -
- `成交量` (int64): -
- `成交额` (float64): -

**示例代码**:
```python
import akshare as ak

stock_board_concept_index_ths_df = ak.stock_board_concept_index_ths(symbol="阿里巴巴概念", start_date="20200101", end_date="20250321")
print(stock_board_concept_index_ths_df)
```

**标签**: ths, stock, index, concept, board, 指数, 股票数据

---

#### ak.stock_board_concept_info_ths

- **描述**: 同花顺-板块-概念板块-板块简介
- **数据源**: http://q.10jqka.com.cn/gn/detail/code/301558/
- **使用限制**: 单次返回所有数据

**输入参数**:
- `symbol` (str)*: symbol: str = "阿里巴巴概念"; 可以通过调用 **ak.stock_board_concept_name_ths()** 查看同花顺的所有概念名称

**输出字段**:
- `项目` (object): -
- `值` (float64): -

**示例代码**:
```python
import akshare as ak

stock_board_concept_info_ths_df = ak.stock_board_concept_info_ths(symbol="阿里巴巴概念")
print(stock_board_concept_info_ths_df)
```

**标签**: ths, stock, concept, board, info, 股票数据

---

#### ak.stock_board_concept_name_em

- **描述**: 东方财富网-行情中心-沪深京板块-概念板块
- **数据源**: https://quote.eastmoney.com/center/boardlist.html#concept_board
- **使用限制**: 单次返回当前时刻所有概念板块的实时行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `排名` (int64): -
- `板块名称` (object): -
- `板块代码` (object): -
- `最新价` (float64): -
- `涨跌额` (float64): -
- `涨跌幅` (float64): 注意单位：%
- `总市值` (int64): -
- `换手率` (float64): 注意单位：%
- `上涨家数` (int64): -
- `下跌家数` (int64): -
- `领涨股票` (object): -
- `领涨股票-涨跌幅` (float64): 注意单位：%

**示例代码**:
```python
import akshare as ak

stock_board_concept_name_em_df = ak.stock_board_concept_name_em()
print(stock_board_concept_name_em_df)
```

**标签**: 行情, stock, concept, board, name, 股票数据, em

---

#### ak.stock_board_concept_spot_em

- **描述**: 东方财富网-行情中心-沪深京板块-概念板块-实时行情
- **数据源**: https://quote.eastmoney.com/bk/90.BK0818.html
- **使用限制**: 单次返回指定概念板块的实时行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `item` (object): -
- `value` (float64): -

**示例代码**:
```python
import akshare as ak

stock_board_concept_spot_em_df = ak.stock_board_concept_spot_em(symbol="可燃冰")
print(stock_board_concept_spot_em_df)
```

**标签**: 行情, stock, concept, board, 股票数据, spot, em, 实时

---

#### ak.stock_board_concept_cons_em

- **描述**: 东方财富-沪深板块-概念板块-板块成份
- **数据源**: http://quote.eastmoney.com/center/boardlist.html#boards-BK06551
- **使用限制**: 单次返回当前时刻所有成份股

**输入参数**:
- `symbol` (str)*: symbol="融资融券"; 支持传入板块代码比如：BK0655，可以通过调用 **ak.stock_board_concept_name_em()** 查看东方财富-概念板块的所有行业名称

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `涨跌额` (float64): -
- `成交量` (float64): 注意单位: 手
- `成交额` (float64): -
- `振幅` (float64): 注意单位: %
- `最高` (float64): -
- `最低` (float64): -
- `今开` (float64): -
- `昨收` (float64): -
- `换手率` (float64): 注意单位: %
- `市盈率-动态` (float64): -
- `市净率` (float64): -

**示例代码**:
```python
import akshare as ak

stock_board_concept_cons_em_df = ak.stock_board_concept_cons_em(symbol="融资融券")
print(stock_board_concept_cons_em_df)
```

**标签**: stock, cons, concept, board, 股票数据, em

---

#### ak.stock_board_concept_hist_em

- **描述**: 东方财富-沪深板块-概念板块-历史行情数据
- **数据源**: http://quote.eastmoney.com/bk/90.BK0715.html
- **使用限制**: 单次返回指定 symbol 和 adjust 的历史数据

**输入参数**:
- `symbol` (str)*: symbol="绿色电力"; 可以通过调用 **ak.stock_board_concept_name_em()** 查看东方财富-概念板块的所有概念代码
- `period` (str)*: period="daily"; choice of {"daily", "weekly", "monthly"}
- `start_date` (str)*: start_date="20220101"
- `end_date` (str)*: end_date="20221128"
- `adjust` (str)*: adjust=""; choice of {'': 不复权, 默认; "qfq": 前复权, "hfq": 后复权}

**输出字段**:
- `日期` (object): -
- `开盘` (float64): -
- `收盘` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `涨跌额` (float64): -
- `成交量` (int64): -
- `成交额` (float64): -
- `振幅` (float64): 注意单位: %
- `换手率` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_board_concept_hist_em_df = ak.stock_board_concept_hist_em(symbol="绿色电力", period="daily", start_date="20220101", end_date="20250227", adjust="")
print(stock_board_concept_hist_em_df)
```

**标签**: 行情, stock, concept, board, 历史, 股票数据, hist, em

---

#### ak.stock_board_concept_hist_min_em

- **描述**: 东方财富-沪深板块-概念板块-分时历史行情数据
- **数据源**: http://quote.eastmoney.com/bk/90.BK0715.html
- **使用限制**: 单次返回指定 symbol 和 period 的历史数据

**输入参数**:
- `symbol` (str)*: symbol="长寿药"; 可以通过调用 **ak.stock_board_concept_name_em()** 查看东方财富-概念板块的所有概念代码
- `period` (str)*: period="5"; choice of {"1", "5", "15", "30", "60"}

**输出字段**:
- `日期时间` (object): -
- `开盘` (float64): -
- `收盘` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `成交量` (int64): -
- `成交额` (float64): -
- `最新价` (float64): -

**示例代码**:
```python
import akshare as ak

stock_board_concept_hist_min_em_df = ak.stock_board_concept_hist_min_em(symbol="长寿药", period="1")
print(stock_board_concept_hist_min_em_df)
```

**标签**: em, 行情, stock, concept, board, 历史, 股票数据, hist, min

---

#### ak.stock_concept_cons_futu

- **描述**: 富途牛牛-主题投资-概念板块-成分股
- **数据源**: https://www.futunn.com/quote/sparks-us
- **使用限制**: 单次返回指定概念板块成分股数据

**输入参数**:
- `symbol` (str)*: symbol="特朗普概念股"; choice of {"巴菲特持仓", "佩洛西持仓", "特朗普概念股"}

**输出字段**:
- `代码` (object): -
- `股票名称` (object): -
- `最新价` (float64): -
- `涨跌额` (float64): -
- `涨跌幅` (object): -
- `成交量` (object): -
- `成交额` (object): -

**示例代码**:
```python
import akshare as ak

stock_concept_cons_futu_df = ak.stock_concept_cons_futu(symbol="特朗普概念股")
print(stock_concept_cons_futu_df)
```

**标签**: stock, cons, concept, 股票数据, futu

---

#### ak.stock_board_industry_summary_ths

- **描述**: 同花顺-同花顺行业一览表
- **数据源**: https://q.10jqka.com.cn/thshy/
- **使用限制**: 单次返回当前时刻同花顺行业一览表

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `板块` (object): -
- `涨跌幅` (object): 注意单位: %
- `总成交量` (float64): 注意单位: 万手
- `总成交额` (float64): 注意单位: 亿元
- `净流入` (float64): 注意单位: 亿元
- `上涨家数` (float64): -
- `下跌家数` (float64): -
- `均价` (float64): -
- `领涨股` (float64): -
- `领涨股-最新价` (object): -
- `领涨股-涨跌幅` (object): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_board_industry_summary_ths_df = ak.stock_board_industry_summary_ths()
print(stock_board_industry_summary_ths_df)
```

**标签**: summary, ths, industry, stock, board, 股票数据

---

#### ak.stock_board_industry_index_ths

- **描述**: 同花顺-板块-行业板块-指数日频率数据
- **数据源**: https://q.10jqka.com.cn/thshy/detail/code/881270/
- **使用限制**: 单次返回所有日频指数数据

**输入参数**:
- `symbol` (str)*: symbol="元件"; 可以通过调用 **ak.stock_board_industry_name_ths()** 查看同花顺的所有行业名称
- `start_date` (str)*: start_date="20200101"; 开始时间
- `end_date` (str)*: end_date="20211027"; 结束时间

**输出字段**:
- `日期` (object): -
- `开盘价` (float64): -
- `最高价` (float64): -
- `最低价` (float64): -
- `收盘价` (float64): -
- `成交量` (int64): -
- `成交额` (float64): -

**示例代码**:
```python
import akshare as ak

stock_board_industry_index_ths_df = ak.stock_board_industry_index_ths(symbol="元件", start_date="20240101", end_date="20240718")
print(stock_board_industry_index_ths_df)
```

**标签**: ths, industry, stock, index, board, 指数, 股票数据

---

#### ak.stock_board_industry_name_em

- **描述**: 东方财富-沪深京板块-行业板块
- **数据源**: https://quote.eastmoney.com/center/boardlist.html#industry_board
- **使用限制**: 单次返回当前时刻所有行业板的实时行情数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `排名` (int64): -
- `板块名称` (object): -
- `板块代码` (object): -
- `最新价` (float64): -
- `涨跌额` (float64): -
- `涨跌幅` (float64): 注意单位：%
- `总市值` (int64): -
- `换手率` (float64): 注意单位：%
- `上涨家数` (int64): -
- `下跌家数` (int64): -
- `领涨股票` (object): -
- `领涨股票-涨跌幅` (float64): 注意单位：%

**示例代码**:
```python
import akshare as ak

stock_board_industry_name_em_df = ak.stock_board_industry_name_em()
print(stock_board_industry_name_em_df)
```

**标签**: industry, stock, board, name, 股票数据, em

---

#### ak.stock_board_industry_spot_em

- **描述**: 东方财富网-沪深板块-行业板块-实时行情
- **数据源**: https://quote.eastmoney.com/bk/90.BK1027.html
- **使用限制**: 单次返回指定板块的实时行情数据

**输入参数**:
- `symbol` (str)*: symbol="小金属"

**输出字段**:
- `item` (object): -
- `value` (float64): -

**示例代码**:
```python
import akshare as ak

stock_board_industry_spot_em_df = ak.stock_board_industry_spot_em(symbol="小金属")
print(stock_board_industry_spot_em_df)
```

**标签**: industry, stock, 行情, board, 股票数据, spot, em, 实时

---

#### ak.stock_board_industry_cons_em

- **描述**: 东方财富-沪深板块-行业板块-板块成份
- **数据源**: https://data.eastmoney.com/bkzj/BK1027.html
- **使用限制**: 单次返回指定 symbol 的所有成份股

**输入参数**:
- `symbol` (str)*: symbol="小金属"; 支持传入板块代码比如：BK1027，可以通过调用 **ak.stock_board_industry_name_em()** 查看东方财富-行业板块的所有行业代码

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `最新价` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `涨跌额` (float64): -
- `成交量` (float64): 注意单位: 手
- `成交额` (float64): -
- `振幅` (float64): 注意单位: %
- `最高` (float64): -
- `最低` (float64): -
- `今开` (float64): -
- `昨收` (float64): -
- `换手率` (float64): 注意单位: %
- `市盈率-动态` (float64): -
- `市净率` (float64): -

**示例代码**:
```python
import akshare as ak

stock_board_industry_cons_em_df = ak.stock_board_industry_cons_em(symbol="小金属")
print(stock_board_industry_cons_em_df)
```

**标签**: industry, stock, cons, board, 股票数据, em

---

#### ak.stock_board_industry_hist_em

- **描述**: 东方财富-沪深板块-行业板块-历史行情数据
- **数据源**: https://quote.eastmoney.com/bk/90.BK1027.html
- **使用限制**: 单次返回指定 symbol 和 adjust 的所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="小金属"; 可以通过调用 **ak.stock_board_industry_name_em()** 查看东方财富-行业板块的所有行业代码
- `start_date` (str)*: start_date="20211201";
- `end_date` (str)*: end_date="20220401";
- `period` (str)*: period="日k"; 周期; choice of {"日k", "周k", "月k"}
- `adjust` (str)*: adjust=""; choice of {'': 不复权, 默认; "qfq": 前复权, "hfq": 后复权}

**输出字段**:
- `日期` (object): -
- `开盘` (float64): -
- `收盘` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `涨跌额` (float64): -
- `成交量` (int64): -
- `成交额` (float64): -
- `振幅` (float64): 注意单位: %
- `换手率` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_board_industry_hist_em_df = ak.stock_board_industry_hist_em(symbol="小金属", start_date="20211201", end_date="20240222", period="日k", adjust="")
print(stock_board_industry_hist_em_df)
```

**标签**: industry, stock, 行情, board, 历史, 股票数据, hist, em

---

#### ak.stock_board_industry_hist_min_em

- **描述**: 东方财富-沪深板块-行业板块-分时历史行情数据
- **数据源**: http://quote.eastmoney.com/bk/90.BK1027.html
- **使用限制**: 单次返回指定 symbol 和 period 的所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="小金属"; 可以通过调用 **ak.stock_board_industry_name_em()** 查看东方财富-行业板块的所有行业代码
- `period` (str)*: period=""; choice of {"1", "5", "15", "30", "60"}

**输出字段**:
- `日期时间` (object): -
- `开盘` (float64): -
- `收盘` (float64): -
- `最高` (float64): -
- `最低` (float64): -
- `成交量` (int64): -
- `成交额` (float64): -
- `最新价` (float64): -

**示例代码**:
```python
import akshare as ak

stock_board_industry_hist_min_em_df = ak.stock_board_industry_hist_min_em(symbol="小金属", period="1")
print(stock_board_industry_hist_min_em_df)
```

**标签**: em, industry, stock, 行情, board, 历史, 股票数据, hist, min

---

#### ak.stock_hot_follow_xq

- **描述**: 雪球-沪深股市-热度排行榜-关注排行榜
- **数据源**: https://xueqiu.com/hq
- **使用限制**: 单次返回指定 symbol 的排行数据

**输入参数**:
- `symbol` (str)*: symbol="最热门"; choice of {"本周新增", "最热门"}

**输出字段**:
- `股票代码` (object): -
- `股票简称` (object): -
- `关注` (float64): -
- `最新价` (float64): 注意单位: 元

**示例代码**:
```python
import akshare as ak

stock_hot_follow_xq_df = ak.stock_hot_follow_xq(symbol="最热门")
print(stock_hot_follow_xq_df)
```

**标签**: xq, stock, follow, hot, 股票数据

---

#### ak.stock_hot_tweet_xq

- **描述**: 雪球-沪深股市-热度排行榜-讨论排行榜
- **数据源**: https://xueqiu.com/hq
- **使用限制**: 单次返回指定 symbol 的排行数据

**输入参数**:
- `symbol` (str)*: symbol="最热门"; choice of {"本周新增", "最热门"}

**输出字段**:
- `股票代码` (object): -
- `股票简称` (object): -
- `关注` (float64): -
- `最新价` (float64): 注意单位: 元

**示例代码**:
```python
import akshare as ak

stock_hot_tweet_xq_df = ak.stock_hot_tweet_xq(symbol="最热门")
print(stock_hot_tweet_xq_df)
```

**标签**: xq, stock, tweet, hot, 股票数据

---

#### ak.stock_hot_deal_xq

- **描述**: 雪球-沪深股市-热度排行榜-交易排行榜
- **数据源**: https://xueqiu.com/hq
- **使用限制**: 单次返回指定 symbol 的排行数据

**输入参数**:
- `symbol` (str)*: symbol="最热门"; choice of {"本周新增", "最热门"}

**输出字段**:
- `股票代码` (object): -
- `股票简称` (object): -
- `关注` (float64): -
- `最新价` (float64): 注意单位: 元

**示例代码**:
```python
import akshare as ak

stock_hot_deal_xq_df = ak.stock_hot_deal_xq(symbol="最热门")
print(stock_hot_deal_xq_df)
```

**标签**: xq, stock, deal, hot, 股票数据

---

#### ak.stock_hot_rank_em

- **描述**: 东方财富网站-股票热度
- **数据源**: http://guba.eastmoney.com/rank/
- **使用限制**: 单次返回当前交易日前 100 个股票的人气排名数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `当前排名` (int64): -
- `代码` (object): -
- `股票名称` (object): -
- `最新价` (float64): -
- `涨跌额` (float64): -
- `涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_hot_rank_em_df = ak.stock_hot_rank_em()
print(stock_hot_rank_em_df)
```

**标签**: 股票, stock, rank, hot, 股票数据, em

---

#### ak.stock_hot_up_em

- **描述**: 东方财富-个股人气榜-飙升榜
- **数据源**: http://guba.eastmoney.com/rank/
- **使用限制**: 单次返回当前交易日前 100 个股票的飙升榜排名数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `排名较昨日变动` (int64): -
- `当前排名` (int64): -
- `代码` (object): -
- `股票名称` (object): -
- `最新价` (float64): -
- `涨跌额` (float64): -
- `涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_hot_up_em_df = ak.stock_hot_up_em()
print(stock_hot_up_em_df)
```

**标签**: stock, up, hot, 股票数据, em

---

#### ak.stock_hk_hot_rank_em

- **描述**: 东方财富-个股人气榜-人气榜-港股市场
- **数据源**: https://guba.eastmoney.com/rank/
- **使用限制**: 单次返回当前交易日前 100 个股票的人气排名数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `当前排名` (int64): -
- `代码` (object): -
- `股票名称` (object): -
- `最新价` (float64): -
- `涨跌幅` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_hk_hot_rank_em_df = ak.stock_hk_hot_rank_em()
print(stock_hk_hot_rank_em_df)
```

**标签**: stock, rank, hk, hot, 股票数据, em

---

#### ak.stock_hot_rank_detail_em

- **描述**: 东方财富网-股票热度-历史趋势及粉丝特征
- **数据源**: http://guba.eastmoney.com/rank/stock?code=000665
- **使用限制**: 单次返回指定 symbol 的股票近期历史数据

**输入参数**:
- `symbol` (str)*: symbol="SZ000665"

**输出字段**:
- `时间` (object): -
- `排名` (int64): -
- `证券代码` (object): -
- `新晋粉丝` (float64): -
- `铁杆粉丝` (float64): -

**示例代码**:
```python
import akshare as ak

stock_hot_rank_detail_em_df = ak.stock_hot_rank_detail_em(symbol="SZ000665")
print(stock_hot_rank_detail_em_df)
```

**标签**: 股票, em, stock, rank, 历史, hot, 股票数据, detail

---

#### ak.stock_hk_hot_rank_detail_em

- **描述**: 东方财富网-股票热度-历史趋势
- **数据源**: https://guba.eastmoney.com/rank/stock?code=HK_00700
- **使用限制**: 单次返回指定 symbol 的股票近期历史数据

**输入参数**:
- `symbol` (str)*: symbol="00700"

**输出字段**:
- `时间` (object): -
- `排名` (int64): -
- `证券代码` (object): -

**示例代码**:
```python
import akshare as ak

stock_hk_hot_rank_detail_em_df = ak.stock_hk_hot_rank_detail_em(symbol="00700")
print(stock_hk_hot_rank_detail_em_df)
```

**标签**: 股票, em, stock, rank, hk, 历史, hot, 股票数据, detail

---

#### ak.stock_irm_cninfo

- **描述**: 互动易-提问
- **数据源**: https://irm.cninfo.com.cn/
- **使用限制**: 单次返回近期 10000 条提问数据

**输入参数**:
- `symbol` (str)*: symbol="002594";

**输出字段**:
- `股票代码` (object): -
- `公司简称` (object): -
- `行业` (object): -
- `行业代码` (object): -
- `问题` (object): -
- `提问者` (object): -
- `来源` (object): -
- `提问时间` (datetime64[ns]): -
- `更新时间` (datetime64[ns]): -
- `提问者编号` (object): -
- `问题编号` (object): -
- `回答ID` (object): -
- `回答内容` (object): -
- `回答者` (object): -

**示例代码**:
```python
import akshare as ak

stock_irm_cninfo_df = ak.stock_irm_cninfo(symbol="002594")
print(stock_irm_cninfo_df)
```

**标签**: stock, irm, cninfo, 股票数据

---

#### ak.stock_irm_ans_cninfo

- **描述**: 互动易-回答
- **数据源**: https://irm.cninfo.com.cn/
- **使用限制**: 单次返回指定 symbol 的回答数据

**输入参数**:
- `symbol` (str)*: symbol="1495108801386602496"; 通过 ak.stock_irm_cninfo 来获取具体的提问者编号

**输出字段**:
- `股票代码` (object): -
- `公司简称` (object): -
- `问题` (object): -
- `回答内容` (object): -
- `提问者` (object): -
- `提问时间` (datetime64[ns]): -
- `回答时间` (datetime64[ns]): -

**示例代码**:
```python
import akshare as ak

stock_irm_ans_cninfo_df = ak.stock_irm_ans_cninfo(symbol="1495108801386602496")
print(stock_irm_ans_cninfo_df)
```

**标签**: irm, stock, ans, cninfo, 股票数据

---

#### ak.stock_sns_sseinfo

- **描述**: 上证e互动-提问与回答
- **数据源**: https://sns.sseinfo.com/company.do?uid=65
- **使用限制**: 单次返回指定 symbol 的提问与回答数据

**输入参数**:
- `symbol` (str)*: symbol="603119"; 股票代码

**输出字段**:
- `股票代码` (object): -
- `公司简称` (object): -
- `问题` (object): -
- `回答` (object): -
- `问题时间` (object): -
- `回答时间` (object): -
- `问题来源` (object): -
- `回答来源` (object): -
- `用户名` (object): -

**示例代码**:
```python
import akshare as ak

stock_sns_sseinfo_df = ak.stock_sns_sseinfo(symbol="603119")
print(stock_sns_sseinfo_df)
```

**标签**: sseinfo, stock, sns, 股票数据

---

#### ak.stock_hot_rank_detail_realtime_em

- **描述**: 东方财富网-个股人气榜-实时变动
- **数据源**: http://guba.eastmoney.com/rank/stock?code=000665
- **使用限制**: 单次返回指定 symbol 的股票近期历史数据

**输入参数**:
- `symbol` (str)*: symbol="SZ000665"

**输出字段**:
- `时间` (object): -
- `排名` (int64): -

**示例代码**:
```python
import akshare as ak

stock_hot_rank_detail_realtime_em_df = ak.stock_hot_rank_detail_realtime_em(symbol="SZ000665")
print(stock_hot_rank_detail_realtime_em_df)
```

**标签**: em, stock, rank, hot, 股票数据, detail, 实时, realtime

---

#### ak.stock_hk_hot_rank_detail_realtime_em

- **描述**: 东方财富网-个股人气榜-实时变动
- **数据源**: https://guba.eastmoney.com/rank/stock?code=HK_00700
- **使用限制**: 单次返回指定 symbol 的股票近期历史数据

**输入参数**:
- `symbol` (str)*: symbol="00700"

**输出字段**:
- `时间` (object): -
- `排名` (int64): -

**示例代码**:
```python
import akshare as ak

stock_hk_hot_rank_detail_realtime_em_df = ak.stock_hk_hot_rank_detail_realtime_em(symbol="00700")
print(stock_hk_hot_rank_detail_realtime_em_df)
```

**标签**: em, stock, rank, hk, hot, 股票数据, detail, 实时, realtime

---

#### ak.stock_hot_keyword_em

- **描述**: 东方财富-个股人气榜-热门关键词
- **数据源**: http://guba.eastmoney.com/rank/stock?code=000665
- **使用限制**: 单次返回指定 symbol 的最近交易日时点数据

**输入参数**:
- `symbol` (str)*: symbol="SZ000665"

**输出字段**:
- `时间` (object): -
- `股票代码` (object): -
- `概念名称` (object): -
- `概念代码` (object): -
- `热度` (int64): -

**示例代码**:
```python
import akshare as ak

stock_hot_keyword_em_df = ak.stock_hot_keyword_em(symbol="SZ000665")
print(stock_hot_keyword_em_df)
```

**标签**: stock, hot, 股票数据, keyword, em

---

#### ak.stock_inner_trade_xq

- **描述**: 雪球-行情中心-沪深股市-内部交易
- **数据源**: https://xueqiu.com/hq/insider
- **使用限制**: 单次返回所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `股票代码` (object): -
- `股票名称` (object): -
- `变动日期` (object): -
- `变动人` (object): -
- `变动股数` (int64): -
- `成交均价` (float64): -
- `变动后持股数` (float64): -
- `与董监高关系` (object): -
- `董监高职务` (object): -

**示例代码**:
```python
import akshare as ak

stock_inner_trade_xq_df = ak.stock_inner_trade_xq()
print(stock_inner_trade_xq_df)
```

**标签**: xq, stock, 股票数据, trade, 行情, inner

---

#### ak.stock_hot_rank_latest_em

- **描述**: 东方财富-个股人气榜-最新排名
- **数据源**: http://guba.eastmoney.com/rank/stock?code=000665
- **使用限制**: 单次返回指定 symbol 的股票近期历史数据

**输入参数**:
- `symbol` (str)*: symbol="SZ000665"

**输出字段**:
- `item` (object): -
- `value` (object): -

**示例代码**:
```python
import akshare as ak

stock_hot_rank_latest_em_df = ak.stock_hot_rank_latest_em(symbol="SZ000665")
print(stock_hot_rank_latest_em_df)
```

**标签**: stock, rank, latest, hot, 股票数据, em

---

#### ak.stock_hk_hot_rank_latest_em

- **描述**: 东方财富-个股人气榜-最新排名
- **数据源**: https://guba.eastmoney.com/rank/stock?code=HK_00700
- **使用限制**: 单次返回指定 symbol 的股票近期历史数据

**输入参数**:
- `symbol` (str)*: symbol="00700"

**输出字段**:
- `item` (object): -
- `value` (object): -

**示例代码**:
```python
import akshare as ak

stock_hk_hot_rank_latest_em_df = ak.stock_hk_hot_rank_latest_em(symbol="00700")
print(stock_hk_hot_rank_latest_em_df)
```

**标签**: stock, rank, hk, latest, hot, 股票数据, em

---

#### ak.stock_hot_search_baidu

- **描述**: 百度股市通-热搜股票
- **数据源**: https://gushitong.baidu.com/expressnews
- **使用限制**: 单次返回指定 symbol, date 和 time 的热搜股票数据

**输入参数**:
- `symbol` (str)*: symbol="A股"; choice of {"全部", "A股", "港股", "美股"}
- `date` (str)*: date="20250616"
- `time` (str)*: time="今日"; choice of {"今日", "1小时"}

**输出字段**:
- `名称/代码` (object): -
- `涨跌幅` (object): -
- `综合热度` (int64): -

**示例代码**:
```python
import akshare as ak

stock_hot_search_baidu_df = ak.stock_hot_search_baidu(symbol="A股", date="20250616", time="今日")
print(stock_hot_search_baidu_df)
```

**标签**: search, stock, baidu, hot, 股票数据, 股票

---

#### ak.stock_hot_rank_relate_em

- **描述**: 东方财富-个股人气榜-相关股票
- **数据源**: http://guba.eastmoney.com/rank/stock?code=000665
- **使用限制**: 单次返回指定 symbol 的股票近期历史数据

**输入参数**:
- `symbol` (str)*: symbol="SZ000665"

**输出字段**:
- `时间` (object): -
- `股票代码` (object): -
- `相关股票代码` (object): -
- `涨跌幅` (float64): -

**示例代码**:
```python
import akshare as ak

stock_hot_rank_relate_em_df = ak.stock_hot_rank_relate_em(symbol="SZ000665")
print(stock_hot_rank_relate_em_df)
```

**标签**: 股票, stock, rank, relate, hot, 股票数据, em

---

#### ak.stock_changes_em

- **描述**: 东方财富-行情中心-盘口异动数据
- **数据源**: http://quote.eastmoney.com/changes/
- **使用限制**: 单次指定 symbol 的最近交易日的盘口异动数据

**输入参数**:
- `symbol` (str)*: symbol="大笔买入"; choice of {'火箭发射', '快速反弹', '大笔买入', '封涨停板', '打开跌停板', '有大买盘', '竞价上涨', '高开5日线', '向上缺口', '60日新高', '60日大幅上涨', '加速下跌', '高台跳水', '大笔卖出', '封跌停板', '打开涨停板', '有大卖盘', '竞价下跌', '低开5日线', '向下缺口', '60日新低', '60日大幅下跌'}

**输出字段**:
- `时间` (object): -
- `代码` (object): -
- `名称` (object): -
- `板块` (object): -
- `相关信息` (object): 注意: 不同的 symbol 的单位不同

**示例代码**:
```python
import akshare as ak

stock_changes_em_df = ak.stock_changes_em(symbol="大笔买入")
print(stock_changes_em_df)
```

**标签**: em, stock, changes, 股票数据, 行情

---

#### ak.stock_board_change_em

- **描述**: 东方财富-行情中心-当日板块异动详情
- **数据源**: https://quote.eastmoney.com/changes/
- **使用限制**: 返回最近交易日的数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `板块名称` (object): -
- `涨跌幅` (float64): 注意单位: %
- `主力净流入` (float64): 注意单位: 万元
- `板块异动总次数` (float64): -
- `板块异动最频繁个股及所属类型-股票代码` (object): -
- `板块异动最频繁个股及所属类型-股票名称` (object): -
- `板块异动最频繁个股及所属类型-买卖方向` (object): -
- `板块具体异动类型列表及出现次数` (object): 返回具体异动的字典

**示例代码**:
```python
import akshare as ak

stock_board_change_em_df = ak.stock_board_change_em()
print(stock_board_change_em_df)
```

**标签**: 行情, stock, change, board, 股票数据, em

---

#### ak.stock_zt_pool_em

- **描述**: 东方财富网-行情中心-涨停板行情-涨停股池
- **数据源**: https://quote.eastmoney.com/ztb/detail#type=ztgc
- **使用限制**: 单次返回指定 date 的涨停股池数据; 该接口只能获取近期的数据

**输入参数**:
- `date` (str)*: date='20241008'

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `涨跌幅` (float64): 注意单位: %
- `最新价` (float64): -
- `成交额` (int64): -
- `流通市值` (float64): -
- `总市值` (float64): -
- `换手率` (float64): 注意单位: %
- `封板资金` (int64): -
- `首次封板时间` (object): 注意格式: 09:25:00
- `最后封板时间` (object): 注意格式: 09:25:00
- `炸板次数` (int64): -
- `涨停统计` (object): -
- `连板数` (int64): 注意格式: 1 为首板
- `所属行业` (object): -

**示例代码**:
```python
import akshare as ak

stock_zt_pool_em_df = ak.stock_zt_pool_em(date='20241008')
print(stock_zt_pool_em_df)
```

**标签**: 行情, stock, pool, 股票数据, zt, em

---

#### ak.stock_zt_pool_previous_em

- **描述**: 东方财富网-行情中心-涨停板行情-昨日涨停股池
- **数据源**: https://quote.eastmoney.com/ztb/detail#type=zrzt
- **使用限制**: 单次返回指定 date 的昨日涨停股池数据; 该接口只能获取近期的数据

**输入参数**:
- `date` (str)*: date='20240415'

**输出字段**:
- `序号` (int32): -
- `代码` (object): -
- `名称` (object): -
- `涨跌幅` (float64): 注意单位: %
- `最新价` (int64): -
- `涨停价` (int64): -
- `成交额` (int64): -
- `流通市值` (float64): -
- `总市值` (float64): -
- `换手率` (float64): 注意单位: %
- `涨速` (float64): 注意单位: %
- `振幅` (float64): 注意单位: %
- `昨日封板时间` (int64): 注意格式: 09:25:00
- `昨日连板数` (int64): 注意格式: 1 为首板
- `涨停统计` (object): -
- `所属行业` (object): -

**示例代码**:
```python
import akshare as ak

stock_zt_pool_previous_em_df = ak.stock_zt_pool_previous_em(date='20240415')
print(stock_zt_pool_previous_em_df)
```

**标签**: 行情, stock, pool, previous, 股票数据, zt, em

---

#### ak.stock_zt_pool_strong_em

- **描述**: 东方财富网-行情中心-涨停板行情-强势股池
- **数据源**: https://quote.eastmoney.com/ztb/detail#type=qsgc
- **使用限制**: 单次返回指定 date 的强势股池数据；该接口只能获取近期的数据

**输入参数**:
- `date` (str)*: date='20241009'

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `涨跌幅` (float64): 注意单位: %
- `最新价` (float64): -
- `涨停价` (float64): -
- `成交额` (int64): -
- `流通市值` (float64): -
- `总市值` (float64): -
- `换手率` (float64): 注意单位: %
- `涨速` (float64): 注意单位: %
- `是否新高` (object): -
- `量比` (float64): -
- `涨停统计` (object): -
- `入选理由` (object): -
- `所属行业` (object): -

**示例代码**:
```python
import akshare as ak

stock_zt_pool_strong_em_df = ak.stock_zt_pool_strong_em(date='20241231')
print(stock_zt_pool_strong_em_df)
```

**标签**: 行情, stock, pool, strong, 股票数据, zt, em

---

#### ak.stock_zt_pool_sub_new_em

- **描述**: 东方财富网-行情中心-涨停板行情-次新股池
- **数据源**: https://quote.eastmoney.com/ztb/detail#type=cxgc
- **使用限制**: 单次返回指定 date 的次新股池数据；该接口只能获取近期的数据

**输入参数**:
- `date` (str)*: date='20241231'

**输出字段**:
- `序号` (int32): -
- `代码` (object): -
- `名称` (object): -
- `涨跌幅` (float64): 注意单位: %
- `最新价` (float64): -
- `涨停价` (float64): -
- `成交额` (int64): -
- `流通市值` (float64): -
- `总市值` (float64): -
- `转手率` (float64): 注意单位: %
- `开板几日` (int64): -
- `开板日期` (int64): -
- `上市日期` (int64): -
- `是否新高` (int64): -
- `涨停统计` (object): -
- `所属行业` (object): -

**示例代码**:
```python
import akshare as ak

stock_zt_pool_sub_new_em_df = ak.stock_zt_pool_sub_new_em(date='20241231')
print(stock_zt_pool_sub_new_em_df)
```

**标签**: 行情, stock, sub, pool, new, 股票数据, zt, em

---

#### ak.stock_zt_pool_zbgc_em

- **描述**: 东方财富网-行情中心-涨停板行情-炸板股池
- **数据源**: https://quote.eastmoney.com/ztb/detail#type=zbgc
- **使用限制**: 单次返回指定 date 的炸板股池数据；该接口只能获取近期的数据

**输入参数**:
- `date` (str)*: date='20241011'

**输出字段**:
- `序号` (int32): -
- `代码` (object): -
- `名称` (object): -
- `涨跌幅` (float64): 注意单位: %
- `最新价` (float64): -
- `涨停价` (float64): -
- `成交额` (int64): -
- `流通市值` (float64): -
- `总市值` (float64): -
- `换手率` (float64): 注意单位: %
- `涨速` (int64): -
- `首次封板时间` (object): 注意格式: 09:25:00
- `炸板次数` (int64): -
- `涨停统计` (int64): -
- `振幅` (object): -
- `所属行业` (object): -

**示例代码**:
```python
import akshare as ak

stock_zt_pool_zbgc_em_df = ak.stock_zt_pool_zbgc_em(date='20241011')
print(stock_zt_pool_zbgc_em_df)
```

**标签**: zbgc, 行情, stock, pool, 股票数据, zt, em

---

#### ak.stock_zt_pool_dtgc_em

- **描述**: 东方财富网-行情中心-涨停板行情-跌停股池
- **数据源**: https://quote.eastmoney.com/ztb/detail#type=zbgc
- **使用限制**: 单次返回指定 date 的跌停股池数据；该接口只能获取近期的数据

**输入参数**:
- `date` (str)*: date='20241011'

**输出字段**:
- `序号` (int64): -
- `代码` (object): -
- `名称` (object): -
- `涨跌幅` (float64): 注意单位: %
- `最新价` (float64): -
- `成交额` (int64): -
- `流通市值` (float64): -
- `总市值` (float64): -
- `动态市盈率` (float64): -
- `换手率` (float64): 注意单位: %
- `封单资金` (int64): -
- `最后封板时间` (object): 注意格式: 09:25:00
- `板上成交额` (int64): -
- `连续跌停` (int64): -
- `开板次数` (int64): -
- `所属行业` (object): -

**示例代码**:
```python
import akshare as ak

stock_zt_pool_dtgc_em_df = ak.stock_zt_pool_dtgc_em(date='20241011')
print(stock_zt_pool_dtgc_em_df)
```

**标签**: 行情, stock, dtgc, pool, 股票数据, zt, em

---

#### ak.stock_market_activity_legu

- **描述**: 乐咕乐股网-赚钱效应分析数据
- **数据源**: https://www.legulegu.com/stockdata/market-activity
- **使用限制**: 单次返回当前赚钱效应分析数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `item` (object): -
- `value` (object): -

**示例代码**:
```python
import akshare as ak

stock_market_activity_legu_df = ak.stock_market_activity_legu()
print(stock_market_activity_legu_df)
```

**标签**: stock, legu, market, 股票数据, activity

---

#### ak.stock_rank_cxfl_ths

- **描述**: 同花顺-数据中心-技术选股-持续放量
- **数据源**: https://data.10jqka.com.cn/rank/cxfl/
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `股票代码` (object): -
- `股票简称` (object): -
- `涨跌幅` (float64): 注意单位: %
- `最新价` (float64): 注意单位: 元
- `成交量` (object): 注意单位: 股
- `基准日成交量` (object): 注意单位: 股
- `放量天数` (int64): -
- `阶段涨跌幅` (float64): 注意单位: %
- `所属行业` (object): -

**示例代码**:
```python
import akshare as ak

stock_rank_cxfl_ths_df = ak.stock_rank_cxfl_ths()
print(stock_rank_cxfl_ths_df)
```

**标签**: ths, stock, cxfl, rank, 股票数据

---

#### ak.stock_rank_cxsl_ths

- **描述**: 同花顺-数据中心-技术选股-持续缩量
- **数据源**: https://data.10jqka.com.cn/rank/cxsl/
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `股票代码` (object): -
- `股票简称` (object): -
- `涨跌幅` (float64): 注意单位: %
- `最新价` (float64): 注意单位: 元
- `成交量` (object): 注意单位: 股
- `基准日成交量` (object): 注意单位: 股
- `缩量天数` (int64): -
- `阶段涨跌幅` (float64): 注意单位: %
- `所属行业` (object): -

**示例代码**:
```python
import akshare as ak

stock_rank_cxsl_ths_df = ak.stock_rank_cxsl_ths()
print(stock_rank_cxsl_ths_df)
```

**标签**: ths, stock, rank, 股票数据, cxsl

---

#### ak.stock_rank_xstp_ths

- **描述**: 同花顺-数据中心-技术选股-向上突破
- **数据源**: https://data.10jqka.com.cn/rank/xstp/
- **使用限制**: 单次返回所有数据

**输入参数**:
- `symbol` (str)*: symbol="500日均线"; choice of {"5日均线", "10日均线", "20日均线", "30日均线", "60日均线", "90日均线", "250日均线", "500日均线"}

**输出字段**:
- `序号` (int64): -
- `股票代码` (object): -
- `股票简称` (object): -
- `最新价` (float64): 注意单位: 元
- `成交额` (object): 注意单位: 元
- `成交量` (object): 注意单位: 股
- `涨跌幅` (float64): 注意单位: %
- `换手率` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_rank_xstp_ths_df = ak.stock_rank_xstp_ths(symbol="500日均线")
print(stock_rank_xstp_ths_df)
```

**标签**: ths, stock, rank, 股票数据, xstp

---

#### ak.stock_rank_xxtp_ths

- **描述**: 同花顺-数据中心-技术选股-向下突破
- **数据源**: https://data.10jqka.com.cn/rank/xxtp/
- **使用限制**: 单次返回所有数据

**输入参数**:
- `symbol` (str)*: symbol="500日均线"; choice of {"5日均线", "10日均线", "20日均线", "30日均线", "60日均线", "90日均线", "250日均线", "500日均线"}

**输出字段**:
- `序号` (int64): -
- `股票代码` (object): -
- `股票简称` (object): -
- `最新价` (float64): 注意单位: 元
- `成交额` (object): 注意单位: 元
- `成交量` (object): 注意单位: 股
- `涨跌幅` (float64): 注意单位: %
- `换手率` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_rank_xxtp_ths_df = ak.stock_rank_xxtp_ths(symbol="500日均线")
print(stock_rank_xxtp_ths_df)
```

**标签**: ths, stock, xxtp, rank, 股票数据

---

#### ak.stock_rank_ljqs_ths

- **描述**: 同花顺-数据中心-技术选股-量价齐升
- **数据源**: https://data.10jqka.com.cn/rank/ljqs/
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `股票代码` (object): -
- `股票简称` (object): -
- `最新价` (float64): 注意单位: 元
- `量价齐升天数` (int64): -
- `阶段涨幅` (float64): 注意单位: %
- `累计换手率` (float64): 注意单位: %
- `所属行业` (object): -

**示例代码**:
```python
import akshare as ak

stock_rank_ljqs_ths_df = ak.stock_rank_ljqs_ths()
print(stock_rank_ljqs_ths_df)
```

**标签**: ljqs, ths, stock, rank, 股票数据

---

#### ak.stock_rank_ljqd_ths

- **描述**: 同花顺-数据中心-技术选股-量价齐跌
- **数据源**: https://data.10jqka.com.cn/rank/ljqd/
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `股票代码` (object): -
- `股票简称` (object): -
- `最新价` (float64): 注意单位: 元
- `量价齐跌天数` (int64): -
- `阶段涨幅` (float64): 注意单位: %
- `累计换手率` (float64): 注意单位: %
- `所属行业` (object): -

**示例代码**:
```python
import akshare as ak

stock_rank_ljqd_ths_df = ak.stock_rank_ljqd_ths()
print(stock_rank_ljqd_ths_df)
```

**标签**: ths, ljqd, stock, rank, 股票数据

---

#### ak.stock_rank_xzjp_ths

- **描述**: 同花顺-数据中心-技术选股-险资举牌
- **数据源**: https://data.10jqka.com.cn/financial/xzjp/
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `序号` (int64): -
- `举牌公告日` (object): -
- `股票代码` (object): -
- `股票简称` (object): -
- `现价` (float64): 注意单位: 元
- `涨跌幅` (float64): 注意单位: %
- `举牌方` (object): -
- `增持数量` (object): 注意单位: 股
- `交易均价` (float64): 注意单位: 元
- `增持数量占总股本比例` (float64): 注意单位: %
- `变动后持股总数` (object): 注意单位: 股
- `变动后持股比例` (float64): 注意单位: %

**示例代码**:
```python
import akshare as ak

stock_rank_xzjp_ths_df = ak.stock_rank_xzjp_ths()
print(stock_rank_xzjp_ths_df)
```

**标签**: ths, stock, rank, 股票数据, xzjp

---

#### ak.stock_esg_rate_sina

- **描述**: 新浪财经-ESG评级中心-ESG评级-ESG评级数据
- **数据源**: https://finance.sina.com.cn/esg/grade.shtml
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `成分股代码` (object): -
- `评级机构` (object): -
- `评级` (object): -
- `评级季度` (object): -
- `标识` (object): -
- `交易市场` (object): -

**示例代码**:
```python
import akshare as ak

stock_esg_rate_sina_df = ak.stock_esg_rate_sina()
print(stock_esg_rate_sina_df)
```

**标签**: stock, esg, 股票数据, sina, rate

---

#### ak.stock_esg_msci_sina

- **描述**: 新浪财经-ESG评级中心-ESG评级-MSCI
- **数据源**: https://finance.sina.com.cn/esg/grade.shtml
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `股票代码` (object): -
- `ESG评分` (object): -
- `环境总评` (float64): -
- `社会责任总评` (float64): -
- `治理总评` (float64): -
- `评级日期` (object): -
- `交易市场` (object): -

**示例代码**:
```python
import akshare as ak

stock_esg_msci_sina_df = ak.stock_esg_msci_sina()
print(stock_esg_msci_sina_df)
```

**标签**: msci, stock, esg, 股票数据, sina

---

#### ak.stock_esg_rft_sina

- **描述**: 新浪财经-ESG评级中心-ESG评级-路孚特
- **数据源**: https://finance.sina.com.cn/esg/grade.shtml
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `股票代码` (object): -
- `ESG评分` (object): -
- `ESG评分日期` (object): -
- `环境总评` (float64): -
- `环境总评日期` (float64): -
- `社会责任总评` (float64): -
- `社会责任总评日期` (object): -
- `治理总评` (object): -
- `治理总评日期` (object): -
- `争议总评` (object): -
- `争议总评日期` (object): -
- `行业` (object): -
- `交易所` (object): -

**示例代码**:
```python
import akshare as ak

stock_esg_rft_sina_df = ak.stock_esg_rft_sina()
print(stock_esg_rft_sina_df)
```

**标签**: stock, esg, 股票数据, sina, rft

---

#### ak.stock_esg_zd_sina

- **描述**: 新浪财经-ESG评级中心-ESG评级-秩鼎
- **数据源**: https://finance.sina.com.cn/esg/grade.shtml
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `股票代码` (object): -
- `ESG评分` (object): -
- `环境总评` (object): -
- `社会责任总评` (object): -
- `治理总评` (object): -
- `评分日期` (object): -

**示例代码**:
```python
import akshare as ak

stock_esg_zd_sina_df = ak.stock_esg_zd_sina()
print(stock_esg_zd_sina_df)
```

**标签**: stock, esg, zd, 股票数据, sina

---

#### ak.stock_esg_hz_sina

- **描述**: 新浪财经-ESG评级中心-ESG评级-华证指数
- **数据源**: https://finance.sina.com.cn/esg/grade.shtml
- **使用限制**: 单次返回所有数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `股票代码` (object): -
- `交易市场` (object): -
- `股票名称` (object): -
- `ESG评分` (float64): -
- `ESG等级` (object): -
- `环境` (float64): -
- `环境等级` (object): -
- `社会` (float64): -
- `社会等级` (object): -
- `公司治理` (float64): -
- `公司治理等级` (object): -

**示例代码**:
```python
import akshare as ak

stock_esg_hz_sina_df = ak.stock_esg_hz_sina()
print(stock_esg_hz_sina_df)
```

**标签**: stock, sina, esg, 指数, 股票数据, hz

---

### 能源数据 (8 个API)

#### ak.energy_carbon_domestic

- **描述**: 碳交易网-行情信息
- **数据源**: http://www.tanjiaoyi.com/
- **使用限制**: 返回指定 symbol 的所有历史数据

**输入参数**:
- `symbol` (str)*: symbol="湖北"; choice of {'湖北', '上海', '北京', '重庆', '广东', '天津', '深圳', '福建'}

**输出字段**:
- `日期` (object): 
- `成交价` (float64): 注意单位: 元
- `成交量` (float64): 注意单位: 吨
- `成交额` (float64): -
- `地点` (object): -

**示例代码**:
```python
import akshare as ak

energy_carbon_domestic_df = ak.energy_carbon_domestic(symbol="湖北")
print(energy_carbon_domestic_df)
```

**标签**: 能源数据, carbon, domestic, energy, 行情

---

#### ak.energy_carbon_bj

- **描述**: 北京市碳排放权电子交易平台-北京市碳排放权公开交易行情
- **数据源**: https://www.bjets.com.cn/article/jyxx/
- **使用限制**: 全部历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): 
- `成交量` (int64): 注意单位: 吨
- `成交均价` (float64): 注意单位: 元/吨
- `成交额` (float64): 注意单位: 元
- `成交单位` (object): -

**示例代码**:
```python
import akshare as ak

energy_carbon_bj_df = ak.energy_carbon_bj()
print(energy_carbon_bj_df)
```

**标签**: 能源数据, carbon, energy, bj, 行情

---

#### ak.energy_carbon_sz

- **描述**: 深圳碳排放交易所-国内碳情
- **数据源**: http://www.cerx.cn/dailynewsCN/index.htm
- **使用限制**: 全部历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `交易日期` (object): -
- `市场交易指数` (object): -
- `开盘价` (float64): -
- `最高价` (float64): -
- `最低价` (float64): -
- `成交均价` (float64): -
- `收盘价` (float64): -
- `成交量` (int64): -
- `成交额` (float64): -

**示例代码**:
```python
import akshare as ak

energy_carbon_sz_df = ak.energy_carbon_sz()
print(energy_carbon_sz_df)
```

**标签**: 能源数据, energy, sz, carbon

---

#### ak.energy_carbon_eu

- **描述**: 深圳碳排放交易所-国际碳情
- **数据源**: http://www.cerx.cn/dailynewsOuter/index.htm
- **使用限制**: 返回从 2018-03-13 至 2020-04-29 的所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `交易日期` (object): -
- `市场交易指数` (object): -
- `开盘价` (float64): -
- `最高价` (float64): -
- `最低价` (float64): -
- `成交均价` (float64): -
- `收盘价` (float64): -
- `成交量` (int64): -
- `成交额` (float64): -

**示例代码**:
```python
import akshare as ak

energy_carbon_eu_df = ak.energy_carbon_eu()
print(energy_carbon_eu_df)
```

**标签**: 能源数据, energy, eu, carbon

---

#### ak.energy_carbon_hb

- **描述**: 湖北碳排放权交易中心-碳排放权交易数据
- **数据源**: http://www.cerx.cn/dailynewsOuter/index.htm
- **使用限制**: 返回从 2014-04-02 至今的所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `成交价` (float64): -
- `成交量` (float64): -
- `最新` (float64): -
- `涨跌` (float64): -

**示例代码**:
```python
import akshare as ak

energy_carbon_hb_df = ak.energy_carbon_hb()
print(energy_carbon_hb_df)
```

**标签**: 能源数据, energy, hb, carbon

---

#### ak.energy_carbon_gz

- **描述**: 广州碳排放权交易中心-行情信息
- **数据源**: http://www.cnemission.com/article/hqxx/
- **使用限制**: 该接口返回从 2013-12-19 至今的所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `日期` (object): -
- `品种` (object): -
- `开盘价` (float64): -
- `收盘价` (float64): -
- `最高价` (float64): -
- `最低价` (float64): -
- `涨跌` (float64): -
- `涨跌幅` (float64): 注意单位: %
- `成交数量` (int64): -
- `成交金额` (float64): -

**示例代码**:
```python
import akshare as ak

energy_carbon_gz_df = ak.energy_carbon_gz()
print(energy_carbon_gz_df)
```

**标签**: 能源数据, carbon, energy, gz, 行情

---

#### ak.energy_oil_hist

- **描述**: 东方财富-数据中心-中国油价-汽柴油历史调价信息
- **数据源**: https://data.eastmoney.com/cjsj/oil_default.html
- **使用限制**: 单次返回中国油价的所有历史数据

**输入参数**:
- `-` (-): -

**输出字段**:
- `调整日期` (object): 价格调整的日期
- `汽油价格` (int64): 注意单位: 元/吨
- `柴油价格` (int64): 注意单位: 元/吨
- `汽油涨幅` (float64): 注意单位: 元/吨
- `柴油涨幅` (float64): 注意单位: 元/吨

**示例代码**:
```python
import akshare as ak

energy_oil_hist_df = ak.energy_oil_hist()
print(energy_oil_hist_df)
```

**标签**: oil, 能源数据, energy, 历史, hist

---

#### ak.energy_oil_detail

- **描述**: 东方财富-数据中心-中国油价-地区油价
- **数据源**: https://data.eastmoney.com/cjsj/oil_default.html
- **使用限制**: 返回指定调价日的全国各地区的油价的历史数据

**输入参数**:
- `date` (str)*: date="20200319"; 此日期为调价日期, 通过调用 ak.energy_oil_hist() 可以获取历史调价日期

**输出字段**:
- `日期` (object): 价格调整的日期
- `地区` (object): 地区
- `V_0` (float64): 0#柴油价格(单位:元/升)
- `V_92` (float64): 92#汽油价格(单位:元/升)
- `V_95` (float64): 95#汽油价格(单位:元/升)
- `V_89` (float64): 89#汽油价格(单位:元/升)
- `ZDE_0` (float64): 0#柴油涨幅(单位:元/升)
- `ZDE_92` (float64): 92#汽油涨幅(单位:元/升)
- `ZDE_95` (float64): 95#汽油涨幅(单位:元/升)
- `ZDE_89` (float64): 89#汽油涨幅(单位:元/升)
- `QE_0` (float64): 上一次调整时0#柴油价格(单位:元/升)
- `QE_92` (float64): 上一次调整时92#汽油价格(单位:元/升)
- `QE_95` (float64): 上一次调整时95#汽油价格(单位:元/升)
- `QE_89` (float64): 上一次调整时89#汽油价格(单位:元/升)

**示例代码**:
```python
import akshare as ak

energy_oil_detail_df = ak.energy_oil_detail(date="20240118")
print(energy_oil_detail_df)
```

**标签**: oil, 能源数据, energy, detail

---

### 银行数据 (1 个API)

#### ak.bank_fjcf_table_detail

- **描述**: 首页-政务信息-行政处罚-银保监分局本级-XXXX行政处罚信息公开表, 是信息公开表不是处罚决定书书
- **数据源**: https://www.cbirc.gov.cn/cn/view/pages/ItemDetail.html?docId=881574&itemId=4115&generaltype=9
- **使用限制**: 单次返回银保监分局本级行政处罚中的指定页数的所有表格数据

**输入参数**:
- `page` (int)*: page=5; 获取前 5 页数据, 并返回处理好后的数据框
- `item` (int)*: item="分局本级"; choice of {"机关", "本级", "分局本级"}
- `begin` (int)*: begin=1; 开始页面

**输出字段**:
- `行政处罚决定书文号` (-): -
- `姓名` (-): -
- `单位` (-): -
- `单位名称` (-): -
- `主要负责人姓名` (-): -
- `主要违法违规事实（案由）` (-): -
- `行政处罚依据` (-): -
- `行政处罚决定` (-): -
- `作出处罚决定的机关名称` (-): -
- `作出处罚决定的日期` (-): -

**示例代码**:
```python
import akshare as ak

bank_fjcf_table_detail_df = ak.bank_fjcf_table_detail(page=5, item="分局本级")
print(bank_fjcf_table_detail_df)
```

**标签**: bank, 银行数据, table, fjcf, detail

---


