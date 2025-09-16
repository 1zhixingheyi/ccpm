"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: 标准数据结构定义
Dependencies: pydantic、datetime、decimal、typing
Status: Development

Description:
    定义适配器层的标准数据模型，用于统一第三方量化库的数据格式。
    所有适配器返回的数据必须符合这些标准模型。

Change History:
- v1.0 (2025-08-28): 初始版本，定义标准数据结构模型
"""

from datetime import datetime, date
from decimal import Decimal
from typing import Any, Dict, List, Optional, Union
from enum import Enum
from pydantic import BaseModel, Field, ConfigDict, validator
import pandas as pd


class MarketType(str, Enum):
    """市场类型枚举"""
    STOCK = "stock"          # 股票市场
    FUND = "fund"            # 基金市场
    BOND = "bond"            # 债券市场
    FUTURE = "future"        # 期货市场
    OPTION = "option"        # 期权市场
    CURRENCY = "currency"    # 外汇市场
    CRYPTO = "crypto"        # 加密货币


class DataSource(str, Enum):
    """数据源枚举"""
    AKSHARE = "akshare"
    TUSHARE = "tushare"
    QMT = "qmt"
    WIND = "wind"
    CZSC = "czsc"
    FINRL = "finrl"
    VNPY = "vnpy"
    BACKTRADER = "backtrader"


class StandardDataModel(BaseModel):
    """标准数据模型基类"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True,
        arbitrary_types_allowed=True
    )
    
    # 元数据信息
    source: DataSource = Field(description="数据来源")
    timestamp: datetime = Field(description="数据时间戳")
    symbol: str = Field(description="标的代码", pattern=r'^\d{6}\.(SH|SZ)$')
    
    # 数据质量标记
    quality_score: float = Field(default=1.0, description="数据质量评分", ge=0, le=1)
    is_validated: bool = Field(default=False, description="是否已验证")
    
    @validator('symbol')
    def validate_symbol_format(cls, v):
        """验证股票代码格式"""
        if not v:
            raise ValueError("Symbol cannot be empty")
        # A股标准格式验证
        import re
        if not re.match(r'^\d{6}\.(SH|SZ)$', v.upper()):
            raise ValueError(f'Invalid A-share symbol format: {v}. Expected format: 000001.SZ')
        return v.upper()


class StandardStockData(StandardDataModel):
    """标准股票数据模型"""
    
    # 基础信息
    name: str = Field(description="股票名称", max_length=50)
    industry: Optional[str] = Field(None, description="所属行业", max_length=50)
    market_type: MarketType = Field(default=MarketType.STOCK, description="市场类型")
    
    # 价格数据
    open: Decimal = Field(description="开盘价", decimal_places=3, gt=0)
    high: Decimal = Field(description="最高价", decimal_places=3, gt=0)
    low: Decimal = Field(description="最低价", decimal_places=3, gt=0)
    close: Decimal = Field(description="收盘价", decimal_places=3, gt=0)
    pre_close: Optional[Decimal] = Field(None, description="昨收价", decimal_places=3)
    
    # 成交数据
    volume: int = Field(description="成交量", ge=0)
    amount: Optional[Decimal] = Field(None, description="成交额", decimal_places=2, ge=0)
    turnover_rate: Optional[float] = Field(None, description="换手率(%)", ge=0, le=100)
    
    # 复权数据
    adj_factor: Optional[float] = Field(None, description="复权因子", gt=0)
    
    @validator('high', 'low', 'open', 'close')
    def validate_price_relationships(cls, v, values):
        """验证价格关系的合理性"""
        if 'low' in values and v < values['low']:
            raise ValueError('Price cannot be lower than low price')
        if 'high' in values and v > values['high']:
            raise ValueError('Price cannot be higher than high price')
        return v
    
    @property
    def change_rate(self) -> Optional[float]:
        """计算涨跌幅"""
        if self.pre_close and self.pre_close > 0:
            return float((self.close - self.pre_close) / self.pre_close)
        return None


class StandardKlineData(StandardDataModel):
    """标准K线数据模型"""
    
    # K线周期
    period: str = Field(description="K线周期", pattern="^(1min|5min|15min|30min|1h|1d|1w|1M)$")
    
    # OHLCV数据
    open: Decimal = Field(description="开盘价", decimal_places=3, gt=0)
    high: Decimal = Field(description="最高价", decimal_places=3, gt=0)
    low: Decimal = Field(description="最低价", decimal_places=3, gt=0)
    close: Decimal = Field(description="收盘价", decimal_places=3, gt=0)
    volume: int = Field(description="成交量", ge=0)
    
    # 扩展数据
    amount: Optional[Decimal] = Field(None, description="成交额", decimal_places=2)
    count: Optional[int] = Field(None, description="成交笔数", ge=0)
    
    @validator('period')
    def validate_period_format(cls, v):
        """验证K线周期格式"""
        valid_periods = ['1min', '5min', '15min', '30min', '1h', '1d', '1w', '1M']
        if v not in valid_periods:
            raise ValueError(f'Invalid period: {v}. Must be one of {valid_periods}')
        return v


class StandardSignal(StandardDataModel):
    """标准信号数据模型"""
    
    # 信号信息
    signal_type: str = Field(description="信号类型", max_length=50)
    signal_name: str = Field(description="信号名称", max_length=100)
    direction: str = Field(description="信号方向", pattern="^(buy|sell|hold)$")
    
    # 信号强度
    strength: float = Field(description="信号强度", ge=0, le=1)
    confidence: float = Field(description="信号置信度", ge=0, le=1)
    
    # 价格信息
    target_price: Optional[Decimal] = Field(None, description="目标价格", decimal_places=3)
    stop_loss: Optional[Decimal] = Field(None, description="止损价格", decimal_places=3)
    take_profit: Optional[Decimal] = Field(None, description="止盈价格", decimal_places=3)
    
    # 策略信息
    strategy_name: str = Field(description="策略名称", max_length=100)
    strategy_params: Dict[str, Any] = Field(default_factory=dict, description="策略参数")
    
    # 有效期
    valid_until: Optional[datetime] = Field(None, description="信号有效期")


class StandardOrder(StandardDataModel):
    """标准订单数据模型"""
    
    # 订单基础信息
    order_id: str = Field(description="订单ID", max_length=50)
    client_order_id: Optional[str] = Field(None, description="客户端订单ID", max_length=50)
    
    # 交易信息
    side: str = Field(description="买卖方向", pattern="^(buy|sell)$")
    quantity: int = Field(description="下单数量", gt=0)
    price: Optional[Decimal] = Field(None, description="下单价格", decimal_places=3)
    order_type: str = Field(description="订单类型", max_length=20)
    
    # 订单状态
    status: str = Field(description="订单状态", max_length=20)
    filled_quantity: int = Field(default=0, description="成交数量", ge=0)
    avg_fill_price: Optional[Decimal] = Field(None, description="平均成交价", decimal_places=3)
    
    # 时间信息
    created_at: datetime = Field(description="创建时间")
    updated_at: datetime = Field(description="更新时间")
    filled_at: Optional[datetime] = Field(None, description="成交时间")
    
    @validator('filled_quantity')
    def validate_filled_quantity(cls, v, values):
        """验证成交数量不超过下单数量"""
        if 'quantity' in values and v > values['quantity']:
            raise ValueError('Filled quantity cannot exceed order quantity')
        return v


class StandardPosition(StandardDataModel):
    """标准持仓数据模型"""
    
    # 持仓信息
    quantity: int = Field(description="持仓数量")
    available_quantity: int = Field(description="可用数量", ge=0)
    frozen_quantity: int = Field(default=0, description="冻结数量", ge=0)
    
    # 成本信息
    avg_cost: Decimal = Field(description="平均成本", decimal_places=3, gt=0)
    total_cost: Decimal = Field(description="总成本", decimal_places=2)
    
    # 盈亏信息
    current_price: Decimal = Field(description="当前价格", decimal_places=3, gt=0)
    market_value: Decimal = Field(description="市值", decimal_places=2)
    unrealized_pnl: Decimal = Field(description="未实现盈亏", decimal_places=2)
    
    # 更新时间
    last_updated: datetime = Field(description="最后更新时间")
    
    @property
    def total_quantity(self) -> int:
        """总持仓数量"""
        return self.quantity + self.frozen_quantity
    
    @property
    def pnl_rate(self) -> float:
        """盈亏比例"""
        if self.total_cost == 0:
            return 0.0
        return float(self.unrealized_pnl / self.total_cost)


class StandardAccount(StandardDataModel):
    """标准账户数据模型"""
    
    # 账户信息
    account_id: str = Field(description="账户ID", max_length=50)
    account_name: str = Field(description="账户名称", max_length=100)
    account_type: str = Field(description="账户类型", max_length=20)
    
    # 资金信息
    total_asset: Decimal = Field(description="总资产", decimal_places=2, ge=0)
    available_cash: Decimal = Field(description="可用资金", decimal_places=2, ge=0)
    frozen_cash: Decimal = Field(default=Decimal('0'), description="冻结资金", decimal_places=2, ge=0)
    market_value: Decimal = Field(description="持仓市值", decimal_places=2, ge=0)
    
    # 盈亏信息
    day_pnl: Decimal = Field(description="当日盈亏", decimal_places=2)
    total_pnl: Decimal = Field(description="总盈亏", decimal_places=2)
    
    # 风控信息
    risk_level: str = Field(description="风险等级", max_length=20)
    margin_ratio: Optional[float] = Field(None, description="保证金比例(%)", ge=0, le=100)
    
    @property
    def total_cash(self) -> Decimal:
        """总现金"""
        return self.available_cash + self.frozen_cash
    
    @property
    def asset_allocation(self) -> Dict[str, float]:
        """资产配置比例"""
        if self.total_asset == 0:
            return {"cash": 0.0, "stock": 0.0}
        
        cash_ratio = float(self.total_cash / self.total_asset)
        stock_ratio = float(self.market_value / self.total_asset)
        
        return {
            "cash": cash_ratio,
            "stock": stock_ratio
        }


class StandardTick(StandardDataModel):
    """标准逐笔数据模型"""
    
    # 价格信息
    price: Decimal = Field(description="成交价格", decimal_places=3, gt=0)
    volume: int = Field(description="成交量", gt=0)
    amount: Decimal = Field(description="成交额", decimal_places=2, gt=0)
    
    # 买卖盘信息
    bid_price: Optional[Decimal] = Field(None, description="买一价", decimal_places=3)
    ask_price: Optional[Decimal] = Field(None, description="卖一价", decimal_places=3)
    bid_volume: Optional[int] = Field(None, description="买一量", ge=0)
    ask_volume: Optional[int] = Field(None, description="卖一量", ge=0)
    
    # 方向信息
    direction: Optional[str] = Field(None, description="主动方向", pattern="^(B|S|N)$")
    
    # 序号信息
    seq_num: Optional[int] = Field(None, description="序列号", ge=0)


class StandardFinancial(StandardDataModel):
    """标准财务数据模型"""
    
    # 报告期信息
    report_period: date = Field(description="报告期")
    report_type: str = Field(description="报告类型", pattern="^(年报|中报|一季报|三季报)$")
    
    # 主要财务指标
    revenue: Optional[Decimal] = Field(None, description="营业收入", decimal_places=2)
    net_profit: Optional[Decimal] = Field(None, description="净利润", decimal_places=2)
    eps: Optional[Decimal] = Field(None, description="每股收益", decimal_places=4)
    roe: Optional[float] = Field(None, description="净资产收益率(%)", ge=0)
    
    # 资产负债信息
    total_assets: Optional[Decimal] = Field(None, description="总资产", decimal_places=2)
    total_liabilities: Optional[Decimal] = Field(None, description="总负债", decimal_places=2)
    shareholders_equity: Optional[Decimal] = Field(None, description="股东权益", decimal_places=2)
    
    # 现金流信息
    operating_cash_flow: Optional[Decimal] = Field(None, description="经营现金流", decimal_places=2)
    investing_cash_flow: Optional[Decimal] = Field(None, description="投资现金流", decimal_places=2)
    financing_cash_flow: Optional[Decimal] = Field(None, description="筹资现金流", decimal_places=2)


class StandardIndicator(StandardDataModel):
    """标准技术指标模型"""
    
    # 指标信息
    indicator_name: str = Field(description="指标名称", max_length=50)
    indicator_params: Dict[str, Any] = Field(default_factory=dict, description="指标参数")
    
    # 指标值
    value: Union[float, Dict[str, float]] = Field(description="指标值")
    
    # 信号信息
    signal: Optional[str] = Field(None, description="信号", pattern="^(buy|sell|hold)$")
    signal_strength: Optional[float] = Field(None, description="信号强度", ge=0, le=1)
    
    @validator('value')
    def validate_indicator_value(cls, v):
        """验证指标值"""
        if isinstance(v, dict):
            # 多值指标验证
            for key, val in v.items():
                if not isinstance(val, (int, float)):
                    raise ValueError(f'Indicator value must be numeric, got {type(val)} for {key}')
        elif not isinstance(v, (int, float)):
            raise ValueError(f'Indicator value must be numeric, got {type(v)}')
        return v


class StandardNews(StandardDataModel):
    """标准新闻数据模型"""
    
    # 新闻信息
    title: str = Field(description="新闻标题", max_length=200)
    content: str = Field(description="新闻内容", max_length=10000)
    author: Optional[str] = Field(None, description="作者", max_length=100)
    
    # 分类信息
    category: Optional[str] = Field(None, description="新闻分类", max_length=50)
    tags: List[str] = Field(default_factory=list, description="新闻标签")
    
    # 情感分析
    sentiment_score: Optional[float] = Field(None, description="情感评分", ge=-1, le=1)
    sentiment_label: Optional[str] = Field(None, description="情感标签", pattern="^(positive|negative|neutral)$")
    
    # 影响范围
    affected_symbols: List[str] = Field(default_factory=list, description="影响股票")
    impact_level: Optional[str] = Field(None, description="影响级别", pattern="^(high|medium|low)$")


class DataRequest(BaseModel):
    """数据请求模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    # 请求信息
    request_id: str = Field(description="请求ID", max_length=50)
    adapter_name: str = Field(description="适配器名称", max_length=50)
    
    # 查询参数
    symbol: Optional[str] = Field(None, description="股票代码")
    symbols: Optional[List[str]] = Field(None, description="股票代码列表")
    start_date: Optional[Union[str, date]] = Field(None, description="开始日期")
    end_date: Optional[Union[str, date]] = Field(None, description="结束日期")
    
    # 数据类型
    data_type: str = Field(description="数据类型", max_length=50)
    period: Optional[str] = Field(None, description="数据周期")
    
    # 过滤条件
    filters: Dict[str, Any] = Field(default_factory=dict, description="过滤条件")
    
    # 请求选项
    use_cache: bool = Field(default=True, description="是否使用缓存")
    timeout: Optional[int] = Field(None, description="超时时间(秒)", ge=1, le=300)
    
    @validator('symbols')
    def validate_symbols_format(cls, v):
        """验证股票代码列表格式"""
        if v:
            for symbol in v:
                if not symbol or len(symbol) != 9:
                    raise ValueError(f'Invalid symbol format: {symbol}')
        return v


class DataBatch(BaseModel):
    """数据批次模型"""
    model_config = ConfigDict(validate_assignment=True)
    
    # 批次信息
    batch_id: str = Field(description="批次ID")
    request: DataRequest = Field(description="原始请求")
    
    # 数据内容
    data: List[StandardDataModel] = Field(description="数据列表")
    
    # 统计信息
    total_count: int = Field(description="总记录数", ge=0)
    valid_count: int = Field(description="有效记录数", ge=0)
    error_count: int = Field(default=0, description="错误记录数", ge=0)
    
    # 处理信息
    processed_at: datetime = Field(description="处理时间")
    processing_time: float = Field(description="处理耗时(秒)", ge=0)
    
    @property
    def success_rate(self) -> float:
        """计算成功率"""
        if self.total_count == 0:
            return 1.0
        return self.valid_count / self.total_count