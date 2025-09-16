"""
市场数据核心模型

定义市场数据服务的核心数据结构，基于Pydantic v2实现：
1. 市场数据请求和响应模型
2. 股票基础信息模型
3. 市场状态和配置模型
4. 数据源配置和管理模型
"""

from pydantic import BaseModel, Field, ConfigDict, validator
from typing import Dict, Any, List, Optional, Union
from datetime import datetime, date, time, timedelta
from enum import Enum
from decimal import Decimal


class DataFrequency(str, Enum):
    """数据频率枚举"""
    TICK = "tick"           # 逐笔数据
    MINUTE_1 = "1m"         # 1分钟
    MINUTE_5 = "5m"         # 5分钟
    MINUTE_15 = "15m"       # 15分钟
    MINUTE_30 = "30m"       # 30分钟
    HOUR_1 = "1h"           # 1小时
    DAY_1 = "1d"            # 日线
    WEEK_1 = "1w"           # 周线
    MONTH_1 = "1M"          # 月线


class MarketType(str, Enum):
    """市场类型枚举"""
    SHENZHEN = "SZ"         # 深交所
    SHANGHAI = "SH"         # 上交所
    BEIJING = "BJ"          # 北交所


class DataAdjustType(str, Enum):
    """数据复权类型"""
    NONE = "none"           # 不复权
    FORWARD = "qfq"         # 前复权
    BACKWARD = "hfq"        # 后复权


class DataSourceType(str, Enum):
    """数据源类型"""
    TUSHARE = "tushare"
    AKSHARE = "akshare"
    QMT = "qmt"
    WIND = "wind"
    CHOICE = "choice"


class StockInfo(BaseModel):
    """股票基础信息模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True,
        extra="forbid"
    )
    
    # 基础标识
    symbol: str = Field(description="股票代码", pattern=r'^[0-9]{6}\.(SZ|SH|BJ)$')
    name: str = Field(description="股票名称", min_length=1)
    market: MarketType = Field(description="所属市场")
    
    # 分类信息
    industry: Optional[str] = Field(description="所属行业", default=None)
    sector: Optional[str] = Field(description="所属板块", default=None)
    concept: List[str] = Field(description="概念标签", default_factory=list)
    
    # 上市信息
    list_date: Optional[date] = Field(description="上市日期", default=None)
    delist_date: Optional[date] = Field(description="退市日期", default=None)
    is_active: bool = Field(description="是否活跃交易", default=True)
    
    # 基本面信息
    total_share: Optional[float] = Field(description="总股本(万股)", ge=0, default=None)
    float_share: Optional[float] = Field(description="流通股本(万股)", ge=0, default=None)
    market_cap: Optional[float] = Field(description="总市值(万元)", ge=0, default=None)
    
    @validator('symbol')
    def validate_symbol_format(cls, v):
        """验证股票代码格式"""
        if not (v.endswith('.SZ') or v.endswith('.SH') or v.endswith('.BJ')):
            raise ValueError('股票代码必须以.SZ、.SH或.BJ结尾')
        return v.upper()


class MarketDataRequest(BaseModel):
    """市场数据请求模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True,
        extra="forbid"
    )
    
    # 基础查询参数
    symbols: List[str] = Field(description="股票代码列表", min_items=1, max_items=1000)
    start_date: Optional[str] = Field(description="开始日期", default=None)
    end_date: Optional[str] = Field(description="结束日期", default=None)
    frequency: DataFrequency = Field(description="数据频率", default=DataFrequency.DAY_1)
    
    # 数据处理参数
    adjust_type: DataAdjustType = Field(description="复权类型", default=DataAdjustType.FORWARD)
    include_suspended: bool = Field(description="包含停牌股票", default=False)
    
    # 数据源配置
    preferred_sources: List[DataSourceType] = Field(
        description="优先数据源", 
        default_factory=lambda: [DataSourceType.TUSHARE]
    )
    fallback_enabled: bool = Field(description="启用数据源切换", default=True)
    
    # 缓存控制
    use_cache: bool = Field(description="使用缓存", default=True)
    cache_ttl_minutes: int = Field(description="缓存TTL(分钟)", default=5, ge=0, le=1440)
    force_refresh: bool = Field(description="强制刷新", default=False)
    
    # 请求元数据
    request_id: Optional[str] = Field(description="请求ID", default=None)
    priority: int = Field(description="请求优先级", default=1, ge=1, le=10)
    timeout_seconds: int = Field(description="超时时间", default=30, ge=5, le=300)
    
    @validator('symbols')
    def validate_symbols(cls, v):
        """验证股票代码列表"""
        if not v:
            raise ValueError('股票代码列表不能为空')
        
        validated_symbols = []
        for symbol in v:
            symbol = symbol.strip().upper()
            if not (symbol.endswith('.SZ') or symbol.endswith('.SH') or symbol.endswith('.BJ')):
                raise ValueError(f'股票代码格式错误: {symbol}')
            validated_symbols.append(symbol)
        
        return validated_symbols
    
    @validator('start_date', 'end_date')
    def validate_dates(cls, v):
        """验证日期格式"""
        if v is None:
            return v
        
        try:
            datetime.strptime(v, '%Y-%m-%d')
            return v
        except ValueError:
            raise ValueError('日期格式必须为YYYY-MM-DD')


class OHLCV(BaseModel):
    """OHLCV数据模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        decimal_places=4  # 价格保留4位小数
    )
    
    symbol: str = Field(description="股票代码")
    timestamp: datetime = Field(description="时间戳")
    
    # OHLCV数据
    open: Decimal = Field(description="开盘价", ge=0, decimal_places=4)
    high: Decimal = Field(description="最高价", ge=0, decimal_places=4)
    low: Decimal = Field(description="最低价", ge=0, decimal_places=4)
    close: Decimal = Field(description="收盘价", ge=0, decimal_places=4)
    volume: int = Field(description="成交量", ge=0)
    
    # 扩展字段
    amount: Optional[Decimal] = Field(description="成交额", ge=0, default=None)
    turnover_rate: Optional[Decimal] = Field(description="换手率(%)", ge=0, le=100, default=None)
    pe_ratio: Optional[Decimal] = Field(description="市盈率", default=None)
    pb_ratio: Optional[Decimal] = Field(description="市净率", ge=0, default=None)
    
    # 技术指标
    ma5: Optional[Decimal] = Field(description="5日均线", default=None)
    ma10: Optional[Decimal] = Field(description="10日均线", default=None)
    ma20: Optional[Decimal] = Field(description="20日均线", default=None)
    
    @validator('high', 'low', 'close')
    def validate_price_relationship(cls, v, values):
        """验证价格关系"""
        if 'open' in values and 'high' in values and 'low' in values:
            open_price = values.get('open')
            high_price = values.get('high') 
            low_price = values.get('low')
            
            if v == high_price and (v < open_price or v < low_price):
                raise ValueError('最高价不能低于开盘价或最低价')
            
            if v == low_price and (v > open_price or v > high_price):
                raise ValueError('最低价不能高于开盘价或最高价')
        
        return v


class MarketDataResponse(BaseModel):
    """市场数据响应模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    # 响应元数据
    request_id: str = Field(description="请求ID")
    timestamp: datetime = Field(default_factory=datetime.now, description="响应时间")
    data_source: DataSourceType = Field(description="数据源")
    
    # 响应数据
    data: List[OHLCV] = Field(description="OHLCV数据列表")
    total_records: int = Field(description="总记录数", ge=0)
    
    # 数据质量
    data_quality_score: float = Field(description="数据质量分数", ge=0, le=1, default=1.0)
    missing_symbols: List[str] = Field(description="缺失的股票代码", default_factory=list)
    error_symbols: List[str] = Field(description="错误的股票代码", default_factory=list)
    
    # 缓存信息
    from_cache: bool = Field(description="来自缓存", default=False)
    cache_hit_rate: Optional[float] = Field(description="缓存命中率", ge=0, le=1, default=None)
    
    # 性能指标
    query_time_ms: float = Field(description="查询时间(毫秒)", ge=0)
    processing_time_ms: float = Field(description="处理时间(毫秒)", ge=0)
    
    @property
    def success_rate(self) -> float:
        """数据获取成功率"""
        total_requested = self.total_records + len(self.missing_symbols) + len(self.error_symbols)
        if total_requested == 0:
            return 0.0
        return self.total_records / total_requested


class MarketStatus(BaseModel):
    """市场状态模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    market: MarketType = Field(description="市场类型")
    is_open: bool = Field(description="是否开市")
    trading_date: date = Field(description="交易日期")
    
    # 交易时段
    morning_open: time = Field(description="上午开市时间", default=time(9, 30))
    morning_close: time = Field(description="上午收市时间", default=time(11, 30))
    afternoon_open: time = Field(description="下午开市时间", default=time(13, 0))
    afternoon_close: time = Field(description="下午收市时间", default=time(15, 0))
    
    # 市场统计
    total_stocks: Optional[int] = Field(description="总股票数", ge=0, default=None)
    trading_stocks: Optional[int] = Field(description="交易股票数", ge=0, default=None)
    suspended_stocks: Optional[int] = Field(description="停牌股票数", ge=0, default=None)
    
    # 市场指数
    index_value: Optional[Decimal] = Field(description="指数值", ge=0, default=None)
    index_change: Optional[Decimal] = Field(description="指数涨跌", default=None)
    index_change_percent: Optional[Decimal] = Field(description="指数涨跌幅(%)", default=None)


class DataSourceConfig(BaseModel):
    """数据源配置模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True
    )
    
    # 基础配置
    source_type: DataSourceType = Field(description="数据源类型")
    name: str = Field(description="数据源名称")
    description: str = Field(description="数据源描述", default="")
    
    # 连接配置
    api_key: Optional[str] = Field(description="API密钥", default=None)
    endpoint: Optional[str] = Field(description="API端点", default=None)
    timeout_seconds: int = Field(description="超时时间", default=30, ge=5)
    max_requests_per_minute: int = Field(description="每分钟最大请求数", default=200, ge=1)
    
    # 数据配置
    supported_frequencies: List[DataFrequency] = Field(
        description="支持的频率",
        default_factory=lambda: [DataFrequency.DAY_1]
    )
    supported_adjust_types: List[DataAdjustType] = Field(
        description="支持的复权类型",
        default_factory=lambda: [DataAdjustType.FORWARD]
    )
    max_symbols_per_request: int = Field(description="单次请求最大股票数", default=100, ge=1)
    
    # 质量配置
    data_delay_seconds: int = Field(description="数据延迟(秒)", default=0, ge=0)
    reliability_score: float = Field(description="可靠性分数", default=1.0, ge=0, le=1)
    cost_per_request: Decimal = Field(description="每次请求成本", default=Decimal('0'), ge=0)
    
    # 状态信息
    is_active: bool = Field(description="是否启用", default=True)
    last_health_check: Optional[datetime] = Field(description="最后健康检查", default=None)
    health_status: str = Field(description="健康状态", default="unknown")
    
    # 限流状态
    current_requests_count: int = Field(description="当前请求计数", default=0, ge=0)
    last_request_reset: datetime = Field(default_factory=datetime.now, description="计数重置时间")
    
    @property
    def requests_remaining(self) -> int:
        """剩余可用请求数"""
        # 检查是否需要重置计数
        now = datetime.now()
        if (now - self.last_request_reset).total_seconds() >= 60:
            return self.max_requests_per_minute
        
        return max(0, self.max_requests_per_minute - self.current_requests_count)
    
    @property
    def can_make_request(self) -> bool:
        """检查是否可以发起请求"""
        return self.is_active and self.requests_remaining > 0


class DataQualityMetrics(BaseModel):
    """数据质量指标模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    # 基础指标
    total_records: int = Field(description="总记录数", ge=0)
    valid_records: int = Field(description="有效记录数", ge=0)
    invalid_records: int = Field(description="无效记录数", ge=0)
    missing_records: int = Field(description="缺失记录数", ge=0)
    
    # 质量评分
    completeness_score: float = Field(description="完整性分数", ge=0, le=1)
    accuracy_score: float = Field(description="准确性分数", ge=0, le=1)
    timeliness_score: float = Field(description="及时性分数", ge=0, le=1)
    consistency_score: float = Field(description="一致性分数", ge=0, le=1)
    
    # 异常检测
    outlier_count: int = Field(description="异常值数量", ge=0, default=0)
    duplicate_count: int = Field(description="重复记录数", ge=0, default=0)
    
    # 时间信息
    data_start_time: Optional[datetime] = Field(description="数据开始时间", default=None)
    data_end_time: Optional[datetime] = Field(description="数据结束时间", default=None)
    check_timestamp: datetime = Field(default_factory=datetime.now, description="检查时间")
    
    @property
    def overall_quality_score(self) -> float:
        """综合质量分数"""
        scores = [
            self.completeness_score,
            self.accuracy_score,
            self.timeliness_score,
            self.consistency_score
        ]
        return sum(scores) / len(scores)
    
    @property
    def data_validity_rate(self) -> float:
        """数据有效率"""
        if self.total_records == 0:
            return 0.0
        return self.valid_records / self.total_records


class MarketDataCache(BaseModel):
    """市场数据缓存模型"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    # 缓存标识
    cache_key: str = Field(description="缓存键")
    symbol: str = Field(description="股票代码")
    frequency: DataFrequency = Field(description="数据频率")
    
    # 缓存数据
    data: List[OHLCV] = Field(description="缓存的OHLCV数据")
    data_quality: DataQualityMetrics = Field(description="数据质量指标")
    
    # 缓存元数据
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    expires_at: datetime = Field(description="过期时间")
    last_accessed: datetime = Field(default_factory=datetime.now, description="最后访问")
    access_count: int = Field(description="访问次数", default=1, ge=1)
    
    # 数据源信息
    source_type: DataSourceType = Field(description="数据源类型")
    source_timestamp: datetime = Field(description="数据源时间戳")
    
    @property
    def is_expired(self) -> bool:
        """检查缓存是否过期"""
        return datetime.now() > self.expires_at
    
    @property
    def time_to_live(self) -> timedelta:
        """缓存剩余生存时间"""
        return self.expires_at - datetime.now()
    
    def touch(self) -> None:
        """更新最后访问时间"""
        self.last_accessed = datetime.now()
        self.access_count += 1