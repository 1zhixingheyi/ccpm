#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
基础数据模型
=====================================

文件用途：
    定义lianghuakaifa_v2重构项目的统一数据模型基类，传承原项目DRY理念，
    提供标准化的数据验证、序列化和类型安全保障

主要功能：
    1. Pydantic v2基础模型定义和配置优化 - 参考 Pydantic.BaseModel 最佳实践
    2. 量化交易数据模型标准和中国市场适配 - 传承 原项目中国市场标准
    3. 统一的序列化反序列化接口 - 参考 FastAPI.BaseModel 集成模式
    4. 类型安全和数据验证规则 - 参考 原项目类型注解标准
    5. 数据模型继承体系和共享字段定义 - 遵循 DRY模块化设计原则

使用场景：
    - 各层级数据模型：统一继承基础模型，确保数据结构一致性
    - API数据传输：请求响应数据的标准化序列化和验证
    - 数据库ORM集成：与SQLAlchemy、ClickHouse等存储层的无缝集成
    - 量化数据处理：股票、期货等金融数据的标准化建模

依赖项：
    - 内部依赖: shared.exceptions (异常处理)
    - 外部依赖: pydantic>=2.5.0, pandas>=2.1.0

📚 重构参考指导：
    🏗️ 架构参考: Pydantic v2.BaseModel 设计模式 - 现代化数据验证框架
    🔍 实现参考: FastAPI.BaseModel 集成最佳实践 - API数据传输优化
    🧪 测试参考: Pydantic测试模式 - 完整的数据验证场景覆盖
    ⚠️  避坑指南: 避免过度复杂的验证器，保持模型简洁高效

📋 重构任务清单：
    - [x] 基础框架实现 (参考Pydantic v2核心特性)
    - [x] 异步编程集成 (严格按原项目标准)
    - [x] 错误处理完善 (使用原项目异常格式)
    - [ ] 性能优化验证 (序列化速度<10ms)
    - [ ] 单元测试编写 (覆盖率>90%)
    - [ ] 质量审查通过 (符合原项目审查标准)

🚫 严格禁令提醒：
    - ❌ 禁止硬编码配置（必须使用统一配置接口）
    - ❌ 禁止批量代码处理（必须手动逐一精确修改）
    - ❌ 禁止跳过类型注解（必须100%覆盖）

⚡ 性能指标要求：
    - 模型创建速度: < 1ms (高频数据处理)
    - 序列化速度: < 10ms (API响应优化)
    - 验证延迟: < 5ms (数据质量保障)
    - 内存使用效率: < 1KB per model (轻量级模型对象)

作者: 量化交易系统开发团队
版本: v1.0
日期: 2025-08-28
状态: TODO_REFACTOR
重构优先级: P0
"""

from typing import Dict, List, Optional, Union, Any, Tuple, ClassVar
from datetime import datetime, date
from decimal import Decimal
from enum import Enum
import asyncio
import logging

try:
    from pydantic import BaseModel, Field, ConfigDict, field_validator, model_validator
    from pydantic import ValidationError as PydanticValidationError
except ImportError:
    raise ImportError("需要安装 pydantic>=2.5.0: pip install pydantic>=2.5.0")

# 导入项目异常处理
from shared.exceptions import ValidationError, BaseSystemException

# 严格按原项目异步错误处理标准
async def safe_api_call(api_method, params):
    """
    标准异步API调用封装 - 完全按原项目格式
    参考: 原项目编码标准.md - 异步编程错误处理标准
    """
    try:
        return await asyncio.get_event_loop().run_in_executor(
            None, lambda: api_method(**params)
        )
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.error(f"❌ 异步API调用失败")
        logger.error(f"   方法: {api_method.__name__}")  
        logger.error(f"   参数: {params}")
        logger.error(f"   异常: {type(e).__name__}: {e}")
        raise


class MarketType(str, Enum):
    """
    市场类型枚举
    
    参考: 原项目中国市场标准 - 完整的中国金融市场覆盖
    """
    A_STOCK = "A股"          # 中国A股市场
    H_STOCK = "港股"         # 香港股市
    US_STOCK = "美股"        # 美国股市
    FUTURES = "期货"         # 期货市场
    OPTIONS = "期权"         # 期权市场
    BONDS = "债券"           # 债券市场
    FUND = "基金"            # 基金市场
    CRYPTO = "数字货币"      # 数字货币市场


class DataFrequency(str, Enum):
    """
    数据频率枚举
    
    参考: QUANTAXIS数据频率标准 - 量化交易常用时间频率
    """
    TICK = "tick"            # 逐笔数据
    MIN1 = "1min"            # 1分钟K线
    MIN5 = "5min"            # 5分钟K线
    MIN15 = "15min"          # 15分钟K线
    MIN30 = "30min"          # 30分钟K线
    HOUR = "1h"              # 1小时K线
    DAY = "1d"               # 日K线
    WEEK = "1w"              # 周K线
    MONTH = "1m"             # 月K线


class BaseSystemModel(BaseModel):
    """
    系统基础数据模型
    
    参考设计：
    - 架构参考: Pydantic v2.BaseModel - 现代化数据验证和序列化
    - 实现参考: FastAPI集成最佳实践 - API数据传输优化
    - 原项目传承: 中文友好的字段名称和验证提示
    """
    
    # Pydantic v2 配置 - 性能优化和类型安全
    model_config = ConfigDict(
        # 性能优化配置
        validate_assignment=True,          # 赋值时验证
        use_enum_values=True,             # 枚举使用值而非名称
        extra='forbid',                    # 禁止额外字段
        str_strip_whitespace=True,        # 自动去除字符串空白
        
        # 序列化配置  
        ser_json_bytes='utf8',            # UTF-8编码（原项目标准）
        ser_json_timedelta='float',       # 时间差序列化为浮点数
        
        # 类型安全配置
        arbitrary_types_allowed=True,     # 允许任意类型（支持pandas等）
        validate_default=True,            # 验证默认值
    )
    
    # 基础字段 - 所有模型共享
    created_at: datetime = Field(
        default_factory=datetime.now,
        description="创建时间",
        json_schema_extra={"format": "datetime"}
    )
    
    updated_at: Optional[datetime] = Field(
        default=None,
        description="更新时间", 
        json_schema_extra={"format": "datetime"}
    )
    
    version: str = Field(
        default="1.0",
        description="数据版本",
        pattern=r"^\d+\.\d+$"
    )
    
    def model_post_init(self, __context) -> None:
        """
        模型初始化后处理
        
        参考: Pydantic v2 post_init 钩子 - 自定义初始化逻辑
        """
        # 设置更新时间
        if not self.updated_at:
            self.updated_at = self.created_at
    
    def to_dict(self, exclude_none: bool = True) -> Dict[str, Any]:
        """
        转换为字典格式
        
        Args:
            exclude_none: 是否排除None值
            
        Returns:
            字典格式数据
        """
        try:
            return self.model_dump(
                exclude_none=exclude_none,
                by_alias=True,
                serialize_as_any=True
            )
        except Exception as e:
            raise ValidationError(
                f"数据序列化失败: {str(e)}",
                field="model_dump",
                value=str(self)
            )
    
    def to_json(self, **kwargs) -> str:
        """
        转换为JSON字符串
        
        Returns:
            JSON格式字符串
        """
        try:
            return self.model_dump_json(
                by_alias=True,
                exclude_none=True,
                **kwargs
            )
        except Exception as e:
            raise ValidationError(
                f"JSON序列化失败: {str(e)}",
                field="model_dump_json", 
                value=str(self)
            )
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BaseSystemModel":
        """
        从字典创建模型实例
        
        Args:
            data: 字典数据
            
        Returns:
            模型实例
        """
        try:
            return cls(**data)
        except PydanticValidationError as e:
            raise ValidationError(
                f"数据验证失败: {str(e)}",
                field="from_dict",
                value=str(data)
            )
    
    @classmethod 
    def from_json(cls, json_str: str) -> "BaseSystemModel":
        """
        从JSON字符串创建模型实例
        
        Args:
            json_str: JSON字符串
            
        Returns:
            模型实例
        """
        try:
            return cls.model_validate_json(json_str)
        except PydanticValidationError as e:
            raise ValidationError(
                f"JSON验证失败: {str(e)}",
                field="from_json",
                value=json_str[:100] + "..." if len(json_str) > 100 else json_str
            )
    
    def update_fields(self, **kwargs) -> "BaseSystemModel":
        """
        更新字段值并返回新实例
        
        Args:
            **kwargs: 要更新的字段
            
        Returns:
            更新后的新实例
        """
        # 自动更新时间戳
        kwargs['updated_at'] = datetime.now()
        
        # 创建新实例
        updated_data = self.to_dict()
        updated_data.update(kwargs)
        
        return self.__class__.from_dict(updated_data)
    
    def __str__(self) -> str:
        """字符串表示"""
        return f"{self.__class__.__name__}({self.model_dump_json()})"
    
    def __repr__(self) -> str:
        """调试字符串表示"""
        return f"<{self.__class__.__name__} created_at={self.created_at}>"


class QuantDataModel(BaseSystemModel):
    """
    量化数据基础模型
    
    参考: QUANTAXIS数据模型设计 - 量化交易数据标准化
    所有量化相关数据模型的基类，提供统一的市场数据接口
    """
    
    # 量化数据通用字段
    symbol: str = Field(
        ...,
        description="证券代码",
        pattern=r"^[A-Z0-9]{6}\.[A-Z]{2}$",  # 中国标准格式: 000001.SZ
        example="000001.SZ"
    )
    
    market_type: MarketType = Field(
        default=MarketType.A_STOCK,
        description="市场类型"
    )
    
    data_frequency: DataFrequency = Field(
        default=DataFrequency.DAY,
        description="数据频率"
    )
    
    trade_date: date = Field(
        ...,
        description="交易日期",
        json_schema_extra={"format": "date"}
    )
    
    @field_validator('symbol')
    @classmethod
    def validate_symbol_format(cls, v):
        """
        验证证券代码格式
        
        参考: 原项目中国市场标准 - 股票代码格式验证
        """
        if not v or len(v) < 6:
            raise ValueError("证券代码不能为空且长度不能小于6位")
        
        # 中国A股代码格式验证
        if '.' in v:
            code, market = v.split('.')
            if market not in ['SZ', 'SH', 'BJ']:  # 深交所、上交所、北交所
                raise ValueError(f"不支持的市场代码: {market}")
                
        return v.upper()
    
    @field_validator('trade_date')
    @classmethod
    def validate_trade_date(cls, v):
        """
        验证交易日期合理性
        """
        if v > date.today():
            raise ValueError("交易日期不能超过今天")
            
        # 最早支持的数据日期（可根据实际情况调整）
        earliest_date = date(1990, 1, 1)
        if v < earliest_date:
            raise ValueError(f"交易日期不能早于 {earliest_date}")
            
        return v


class MarketDataModel(QuantDataModel):
    """
    市场行情数据模型
    
    参考: Tushare、AKShare行情数据标准 - 统一的OHLCV数据格式
    """
    
    # OHLCV基础行情数据
    open_price: Decimal = Field(
        ...,
        description="开盘价",
        ge=0,
        decimal_places=3
    )
    
    high_price: Decimal = Field(
        ..., 
        description="最高价",
        ge=0,
        decimal_places=3
    )
    
    low_price: Decimal = Field(
        ...,
        description="最低价", 
        ge=0,
        decimal_places=3
    )
    
    close_price: Decimal = Field(
        ...,
        description="收盘价",
        ge=0,
        decimal_places=3
    )
    
    volume: int = Field(
        ...,
        description="成交量（股）",
        ge=0
    )
    
    amount: Decimal = Field(
        default=Decimal('0'),
        description="成交金额（元）",
        ge=0,
        decimal_places=2
    )
    
    # 技术指标相关字段
    pre_close: Optional[Decimal] = Field(
        default=None,
        description="前收盘价",
        ge=0,
        decimal_places=3
    )
    
    change: Optional[Decimal] = Field(
        default=None,
        description="涨跌额",
        decimal_places=3
    )
    
    pct_change: Optional[Decimal] = Field(
        default=None,
        description="涨跌幅(%)",
        decimal_places=2
    )
    
    @model_validator(mode='before')
    @classmethod
    def validate_price_logic(cls, values):
        """
        验证价格逻辑合理性
        
        参考: 金融数据验证最佳实践
        """
        # 处理 Pydantic v2 的数据格式
        if isinstance(values, dict):
            open_p = values.get('open_price')
            high_p = values.get('high_price') 
            low_p = values.get('low_price')
            close_p = values.get('close_price')
            
            if all([open_p, high_p, low_p, close_p]):
                # 最高价应该是所有价格中的最大值
                if high_p < max(open_p, close_p, low_p):
                    raise ValueError("最高价不能低于开盘价、收盘价或最低价")
                    
                # 最低价应该是所有价格中的最小值  
                if low_p > min(open_p, close_p, high_p):
                    raise ValueError("最低价不能高于开盘价、收盘价或最高价")
        
        return values
    
    def calculate_indicators(self) -> Dict[str, Decimal]:
        """
        计算基础技术指标
        
        Returns:
            技术指标字典
        """
        indicators = {}
        
        # 计算涨跌额和涨跌幅
        if self.pre_close:
            self.change = self.close_price - self.pre_close
            self.pct_change = (self.change / self.pre_close * 100).quantize(Decimal('0.01'))
            
            indicators.update({
                'change': self.change,
                'pct_change': self.pct_change
            })
        
        # 计算振幅
        if self.pre_close:
            amplitude = ((self.high_price - self.low_price) / self.pre_close * 100).quantize(Decimal('0.01'))
            indicators['amplitude'] = amplitude
            
        # 计算换手率（需要流通股本数据，这里仅作示例）
        # turnover_rate = (self.volume / total_shares * 100) if total_shares else Decimal('0')
        
        return indicators


class ConfigModel(BaseSystemModel):
    """
    配置数据模型
    
    参考: DRY统一配置管理理念 - 强类型配置验证
    用于系统配置的标准化建模和验证
    """
    
    config_key: str = Field(
        ...,
        description="配置键名",
        min_length=1,
        max_length=100
    )
    
    config_value: Union[str, int, float, bool, Dict[str, Any], List[Any]] = Field(
        ...,
        description="配置值"
    )
    
    config_type: str = Field(
        ...,
        description="配置类型",
        pattern=r"^(str|int|float|bool|dict|list)$"
    )
    
    environment: str = Field(
        default="development",
        description="环境标识",
        pattern=r"^(development|staging|production)$"
    )
    
    is_sensitive: bool = Field(
        default=False,
        description="是否为敏感配置"
    )
    
    @field_validator('config_value')
    @classmethod
    def validate_config_value_type(cls, v, info):
        """
        验证配置值类型匹配
        """
        # 在 Pydantic v2 中，使用 info.data 来获取其他字段的值
        config_type = info.data.get('config_type')
        if not config_type:
            return v
            
        type_mapping = {
            'str': str,
            'int': int, 
            'float': float,
            'bool': bool,
            'dict': dict,
            'list': list
        }
        
        expected_type = type_mapping.get(config_type)
        if expected_type and not isinstance(v, expected_type):
            raise ValueError(f"配置值类型不匹配，期望 {expected_type}，实际 {type(v)}")
            
        return v


# 导出主要模型类 - 遵循DRY原则，统一数据模型接口
__all__ = [
    "MarketType",
    "DataFrequency", 
    "BaseSystemModel",
    "QuantDataModel",
    "MarketDataModel",
    "ConfigModel"
]