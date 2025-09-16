"""
File Version: v1.0
Created Date: 2025-08-31
Last Modified: 2025-08-31
Author: 多专家决策系统 - 数据模型专家
Purpose: 财务数据服务模型定义
Dependencies: pydantic v2, datetime, decimal
Status: Implementation

Description:
    财务数据服务的核心数据模型定义，基于Pydantic v2实现，
    提供财务指标、报表数据的标准化数据结构。

Change History:
- v1.0 (2025-08-31): 初始版本，基于多专家决策系统数据模型设计规范
"""

from datetime import datetime, date
from decimal import Decimal
from typing import Optional, List, Dict, Any, Union
from enum import Enum

from pydantic import BaseModel, Field, ConfigDict
from L_SERVICE.base.models.service_models import BaseServiceRequest, BaseServiceResponse


# ============ 枚举类型定义 ============

class FinancialMetricsType(str, Enum):
    """财务数据类型枚举"""
    INDICATORS = "financial_indicators"      # 财务指标
    INCOME = "income_statement"             # 利润表
    BALANCE = "balance_sheet"               # 资产负债表
    CASHFLOW = "cashflow_statement"         # 现金流量表
    DAILY_BASIC = "daily_basic"             # 每日估值指标
    COMPREHENSIVE = "comprehensive"          # 综合财务数据


class ReportType(str, Enum):
    """报告类型枚举"""
    ANNUAL = "年报"          # 年报
    SEMI_ANNUAL = "中报"     # 中报  
    QUARTERLY_1 = "一季报"   # 一季报
    QUARTERLY_3 = "三季报"   # 三季报
    OTHER = "其他"           # 其他


class ReportPeriod(str, Enum):
    """报告期类型"""
    LATEST = "latest"        # 最新期
    ANNUAL = "annual"        # 年报
    QUARTERLY = "quarterly"  # 季报
    TTM = "ttm"             # 过去12个月


# ============ 基础数据模型 ============

class FinancialIndicator(BaseModel):
    """财务指标数据模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True
    )
    
    symbol: str = Field(..., description="股票代码")
    end_date: date = Field(..., description="报告期结束日期")
    report_type: ReportType = Field(..., description="报告类型")
    
    # 盈利能力指标
    roe: Optional[float] = Field(None, description="净资产收益率(%)")
    roa: Optional[float] = Field(None, description="总资产收益率(%)")
    gross_profit_margin: Optional[float] = Field(None, description="毛利率(%)")
    net_profit_margin: Optional[float] = Field(None, description="净利率(%)")
    
    # 运营能力指标
    inventory_turnover: Optional[float] = Field(None, description="存货周转率")
    accounts_receivable_turnover: Optional[float] = Field(None, description="应收账款周转率")
    total_asset_turnover: Optional[float] = Field(None, description="总资产周转率")
    
    # 偿债能力指标
    current_ratio: Optional[float] = Field(None, description="流动比率")
    quick_ratio: Optional[float] = Field(None, description="速动比率")
    debt_to_equity: Optional[float] = Field(None, description="负债权益比")
    debt_to_asset: Optional[float] = Field(None, description="资产负债率(%)")
    
    # 成长能力指标
    revenue_growth: Optional[float] = Field(None, description="营业收入增长率(%)")
    net_profit_growth: Optional[float] = Field(None, description="净利润增长率(%)")
    
    # 每股指标
    eps: Optional[Decimal] = Field(None, description="基本每股收益(元)")
    bps: Optional[Decimal] = Field(None, description="每股净资产(元)")
    operating_cash_flow_per_share: Optional[Decimal] = Field(None, description="每股经营现金流(元)")
    
    # 估值指标
    pe_ratio: Optional[float] = Field(None, description="市盈率(倍)")
    pb_ratio: Optional[float] = Field(None, description="市净率(倍)")
    ps_ratio: Optional[float] = Field(None, description="市销率(倍)")
    
    data_source: str = Field(default="tushare", description="数据来源")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")


class IncomeStatement(BaseModel):
    """利润表数据模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    symbol: str = Field(..., description="股票代码")
    end_date: date = Field(..., description="报告期结束日期") 
    report_type: ReportType = Field(..., description="报告类型")
    
    # 收入项目
    total_revenue: Optional[Decimal] = Field(None, description="营业总收入(万元)")
    revenue: Optional[Decimal] = Field(None, description="营业收入(万元)")
    
    # 成本费用
    total_cost: Optional[Decimal] = Field(None, description="营业总成本(万元)")
    oper_cost: Optional[Decimal] = Field(None, description="营业成本(万元)")
    sell_exp: Optional[Decimal] = Field(None, description="销售费用(万元)")
    admin_exp: Optional[Decimal] = Field(None, description="管理费用(万元)")
    fin_exp: Optional[Decimal] = Field(None, description="财务费用(万元)")
    rd_exp: Optional[Decimal] = Field(None, description="研发费用(万元)")
    
    # 利润项目
    operate_profit: Optional[Decimal] = Field(None, description="营业利润(万元)")
    total_profit: Optional[Decimal] = Field(None, description="利润总额(万元)")
    income_tax: Optional[Decimal] = Field(None, description="所得税费用(万元)")
    n_income: Optional[Decimal] = Field(None, description="净利润(万元)")
    n_income_attr_p: Optional[Decimal] = Field(None, description="归属于母公司净利润(万元)")
    
    # 每股收益
    basic_eps: Optional[Decimal] = Field(None, description="基本每股收益(元)")
    diluted_eps: Optional[Decimal] = Field(None, description="稀释每股收益(元)")
    
    data_source: str = Field(default="tushare", description="数据来源")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")


class BalanceSheet(BaseModel):
    """资产负债表数据模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    symbol: str = Field(..., description="股票代码")
    end_date: date = Field(..., description="报告期结束日期")
    report_type: ReportType = Field(..., description="报告类型")
    
    # 资产项目
    total_assets: Optional[Decimal] = Field(None, description="资产总计(万元)")
    total_cur_assets: Optional[Decimal] = Field(None, description="流动资产合计(万元)")
    money_cap: Optional[Decimal] = Field(None, description="货币资金(万元)")
    accounts_receiv: Optional[Decimal] = Field(None, description="应收账款(万元)")
    inventories: Optional[Decimal] = Field(None, description="存货(万元)")
    total_nca: Optional[Decimal] = Field(None, description="非流动资产合计(万元)")
    fix_assets: Optional[Decimal] = Field(None, description="固定资产(万元)")
    intan_assets: Optional[Decimal] = Field(None, description="无形资产(万元)")
    
    # 负债项目  
    total_liab: Optional[Decimal] = Field(None, description="负债合计(万元)")
    total_cur_liab: Optional[Decimal] = Field(None, description="流动负债合计(万元)")
    accounts_payable: Optional[Decimal] = Field(None, description="应付账款(万元)")
    short_loan: Optional[Decimal] = Field(None, description="短期借款(万元)")
    total_ncl: Optional[Decimal] = Field(None, description="非流动负债合计(万元)")
    long_loan: Optional[Decimal] = Field(None, description="长期借款(万元)")
    
    # 所有者权益
    total_hldr_eqy_exc_min_int: Optional[Decimal] = Field(None, description="股东权益合计(万元)")
    total_equity: Optional[Decimal] = Field(None, description="所有者权益合计(万元)")
    cap_stk: Optional[Decimal] = Field(None, description="股本(万元)")
    cap_rese: Optional[Decimal] = Field(None, description="资本公积(万元)")
    undistr_porfit: Optional[Decimal] = Field(None, description="未分配利润(万元)")
    
    data_source: str = Field(default="tushare", description="数据来源")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")


class CashFlowStatement(BaseModel):
    """现金流量表数据模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    symbol: str = Field(..., description="股票代码")
    end_date: date = Field(..., description="报告期结束日期")
    report_type: ReportType = Field(..., description="报告类型")
    
    # 经营活动现金流量
    c_fr_sale_sg: Optional[Decimal] = Field(None, description="销售商品、提供劳务收到的现金(万元)")
    c_paid_goods_s: Optional[Decimal] = Field(None, description="购买商品、接受劳务支付的现金(万元)")
    c_paid_to_for_empl: Optional[Decimal] = Field(None, description="支付给职工以及为职工支付的现金(万元)")
    c_paid_for_taxes: Optional[Decimal] = Field(None, description="支付的各项税费(万元)")
    n_cashflow_act: Optional[Decimal] = Field(None, description="经营活动产生的现金流量净额(万元)")
    
    # 投资活动现金流量
    c_disp_withdrwl_invest: Optional[Decimal] = Field(None, description="收回投资收到的现金(万元)")
    c_recp_return_invest: Optional[Decimal] = Field(None, description="取得投资收益收到的现金(万元)")
    c_pay_acq_const_fiolta: Optional[Decimal] = Field(None, description="购建固定资产、无形资产和其他长期资产支付的现金(万元)")
    c_paid_invest: Optional[Decimal] = Field(None, description="投资支付的现金(万元)")
    n_cashflow_inv_act: Optional[Decimal] = Field(None, description="投资活动产生的现金流量净额(万元)")
    
    # 筹资活动现金流量  
    c_cap_stk_cash_in: Optional[Decimal] = Field(None, description="吸收投资收到的现金(万元)")
    c_borrow: Optional[Decimal] = Field(None, description="取得借款收到的现金(万元)")
    c_pay_debt_cash: Optional[Decimal] = Field(None, description="偿还债务支付的现金(万元)")
    c_pay_dist_dpcp_int_exp: Optional[Decimal] = Field(None, description="分配股利、利润或偿付利息支付的现金(万元)")
    n_cash_flows_fnc_act: Optional[Decimal] = Field(None, description="筹资活动产生的现金流量净额(万元)")
    
    # 现金及现金等价物净增加额
    c_cash_equ_end_period: Optional[Decimal] = Field(None, description="期末现金及现金等价物余额(万元)")
    c_cash_equ_beg_period: Optional[Decimal] = Field(None, description="期初现金及现金等价物余额(万元)")
    n_incr_cash_cash_equ: Optional[Decimal] = Field(None, description="现金及现金等价物净增加额(万元)")
    
    data_source: str = Field(default="tushare", description="数据来源")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")


class DailyBasic(BaseModel):
    """每日估值指标数据模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    symbol: str = Field(..., description="股票代码")
    trade_date: date = Field(..., description="交易日期")
    
    # 估值指标
    pe: Optional[float] = Field(None, description="市盈率(倍)")
    pe_ttm: Optional[float] = Field(None, description="市盈率TTM(倍)")
    pb: Optional[float] = Field(None, description="市净率(倍)")
    ps: Optional[float] = Field(None, description="市销率(倍)")
    ps_ttm: Optional[float] = Field(None, description="市销率TTM(倍)")
    
    # 市值指标
    total_mv: Optional[Decimal] = Field(None, description="总市值(万元)")
    circ_mv: Optional[Decimal] = Field(None, description="流通市值(万元)")
    
    # 股本结构
    total_share: Optional[float] = Field(None, description="总股本(万股)")
    float_share: Optional[float] = Field(None, description="流通股本(万股)")
    free_share: Optional[float] = Field(None, description="自由流通股本(万股)")
    
    # 换手率
    turnover_rate: Optional[float] = Field(None, description="换手率(%)")
    turnover_rate_f: Optional[float] = Field(None, description="换手率(自由流通股)(%)")
    
    data_source: str = Field(default="tushare", description="数据来源")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")


# ============ 请求响应模型 ============

class FinancialDataRequest(BaseServiceRequest):
    """财务数据请求模型"""
    symbol: str = Field(..., description="股票代码")
    metrics_type: FinancialMetricsType = Field(..., description="数据类型")
    period: Optional[str] = Field(None, description="报告期 (YYYYMMDD格式)")
    report_period: ReportPeriod = Field(ReportPeriod.LATEST, description="报告期类型")
    metrics: Optional[List[str]] = Field(None, description="指定指标列表")
    quarters: int = Field(4, description="获取季度数", ge=1, le=20)
    
    # 请求选项
    use_cache: bool = Field(True, description="是否使用缓存")
    cache_ttl: Optional[int] = Field(3600, description="缓存TTL(秒)")
    data_source: str = Field("tushare", description="数据源")


class FinancialDataResponse(BaseServiceResponse):
    """财务数据响应模型"""
    data: Union[
        FinancialIndicator,
        IncomeStatement, 
        BalanceSheet,
        CashFlowStatement,
        DailyBasic,
        List[FinancialIndicator],
        List[IncomeStatement],
        List[BalanceSheet], 
        List[CashFlowStatement],
        List[DailyBasic],
        Dict[str, Any]
    ] = Field(..., description="财务数据")
    
    metrics_type: FinancialMetricsType = Field(..., description="数据类型")
    symbol: str = Field(..., description="股票代码")
    period: Optional[str] = Field(None, description="报告期")
    data_source: str = Field("tushare", description="数据源")
    quota_used: int = Field(0, description="使用配额数")
    cache_hit: bool = Field(False, description="是否缓存命中")


class ComprehensiveFinancialData(BaseModel):
    """综合财务数据模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    symbol: str = Field(..., description="股票代码")
    period: Optional[str] = Field(None, description="报告期")
    
    # 各类财务数据
    financial_indicators: Optional[FinancialIndicator] = Field(None, description="财务指标")
    income_statement: Optional[IncomeStatement] = Field(None, description="利润表")
    balance_sheet: Optional[BalanceSheet] = Field(None, description="资产负债表")
    cashflow_statement: Optional[CashFlowStatement] = Field(None, description="现金流量表")
    daily_basic: Optional[DailyBasic] = Field(None, description="每日估值指标")
    
    # 元数据
    data_source: str = Field("tushare", description="数据源")
    data_quality_score: float = Field(1.0, description="数据质量评分", ge=0.0, le=1.0)
    total_quota_used: int = Field(0, description="总配额使用量")
    response_time_ms: float = Field(0.0, description="响应时间(毫秒)")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    
    
class FinancialTrendData(BaseModel):
    """财务趋势分析数据模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    symbol: str = Field(..., description="股票代码")
    metric_name: str = Field(..., description="指标名称")
    periods: List[str] = Field(..., description="期间列表")
    values: List[Optional[float]] = Field(..., description="指标值列表")
    
    # 趋势分析
    trend_direction: str = Field("", description="趋势方向: 上升/下降/平稳")
    growth_rate: Optional[float] = Field(None, description="增长率(%)")
    volatility: Optional[float] = Field(None, description="波动率")
    
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")