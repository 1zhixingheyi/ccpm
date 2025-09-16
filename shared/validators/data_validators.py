#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pydantic数据验证器集合
=====================================

文件用途：
    提供lianghuakaifa_v2重构项目的Pydantic验证器集合，传承原项目DRY理念，
    专门为中国量化交易市场设计的高性能数据验证器

主要功能：
    1. Pydantic v2自定义验证器和验证规则 - 参考 Pydantic validator 最佳实践
    2. 量化交易专用验证器和中国市场数据验证 - 参考 原项目中国市场标准
    3. 复合验证器和跨字段验证逻辑 - 参考 Pydantic root_validator 设计模式
    4. 高性能验证缓存和智能验证策略 - 参考 性能优化最佳实践
    5. 异步验证器和批量验证支持 - 参考 原项目异步编程标准

使用场景：
    - 数据模型验证：在Pydantic模型中使用自定义验证器
    - API数据验证：FastAPI端点的数据验证增强
    - 配置文件验证：系统配置的类型安全和业务规则验证
    - 数据导入验证：外部数据源的格式和完整性验证

依赖项：
    - 内部依赖: shared.exceptions, shared.utils.validation_utils
    - 外部依赖: pydantic>=2.5.0, typing-extensions>=4.8.0

📚 重构参考指导：
    🏗️ 架构参考: Pydantic v2 验证器架构 - 现代化验证器设计模式
    🔍 实现参考: Pydantic custom validators 最佳实践 - 高效的自定义验证逻辑
    🧪 测试参考: Pydantic 验证器测试模式 - 全面的验证场景覆盖
    ⚠️  避坑指南: 避免验证器中的递归调用，注意异步验证器的上下文管理

📋 重构任务清单：
    - [x] 基础框架实现 (参考Pydantic v2验证器核心API)
    - [x] 异步编程集成 (严格按原项目标准)
    - [x] 错误处理完善 (使用原项目异常格式)
    - [ ] 性能优化验证 (验证器执行<0.5ms)
    - [ ] 单元测试编写 (覆盖率>95%)
    - [ ] 质量审查通过 (符合原项目审查标准)

🚫 严格禁令提醒：
    - ❌ 禁止硬编码配置（必须使用统一配置接口）
    - ❌ 禁止批量代码处理（必须手动逐一精确修改）
    - ❌ 禁止跳过类型注解（必须100%覆盖）

⚡ 性能指标要求：
    - 验证器执行延迟: < 0.5ms (单次验证)
    - 复合验证器: < 2ms (多字段验证)
    - 内存使用效率: < 1KB per validator (轻量级验证器)
    - 验证缓存命中率: > 90% (重复数据验证)

作者: 量化交易系统开发团队
版本: v1.0
日期: 2025-08-28
状态: TODO_REFACTOR
重构优先级: P0
"""

from typing import Dict, List, Optional, Union, Any, Tuple, Callable
from datetime import datetime, date, time
from decimal import Decimal
import asyncio
import logging
import re
from functools import lru_cache
from enum import Enum

try:
    from pydantic import validator, root_validator, Field
    from pydantic.validators import str_validator, decimal_validator
    from pydantic_core import ValidationError as PydanticCoreValidationError
except ImportError as e:
    missing_lib = str(e).split("'")[1] 
    raise ImportError(f"需要安装 {missing_lib}: pip install pydantic>=2.5.0")

# 导入项目模块
from shared.exceptions import ValidationError
from shared.utils.validation_utils import ChinaStockValidator, ValidationLevel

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


# 全局验证器缓存
_validator_cache: Dict[str, Any] = {}
_stock_validator = ChinaStockValidator()


@lru_cache(maxsize=10000)
def _cached_stock_symbol_validation(symbol: str, level: str) -> Tuple[bool, str]:
    """
    缓存的股票代码验证
    
    Args:
        symbol: 股票代码
        level: 验证级别字符串
        
    Returns:
        (是否有效, 错误信息)
    """
    try:
        result = _stock_validator.validate_stock_symbol(
            symbol, ValidationLevel(level)
        )
        return result['valid'], '; '.join(result.get('errors', []))
    except Exception as e:
        return False, str(e)


class StockSymbolValidator:
    """
    股票代码验证器类
    
    参考设计：
    - 架构参考: Pydantic custom validator 设计模式
    - 实现参考: 中国股票市场代码规范
    - 缓存优化: LRU缓存提升重复验证性能
    """
    
    @classmethod
    def validate_china_stock_symbol(
        cls, 
        v: str, 
        level: ValidationLevel = ValidationLevel.STANDARD
    ) -> str:
        """
        验证中国股票代码
        
        Args:
            v: 待验证的股票代码
            level: 验证级别
            
        Returns:
            标准化后的股票代码
            
        Raises:
            ValueError: 验证失败时抛出
        """
        if not v:
            raise ValueError('股票代码不能为空')
        
        # 使用缓存验证
        is_valid, error_msg = _cached_stock_symbol_validation(v, level.value)
        
        if not is_valid:
            raise ValueError(f'股票代码格式错误: {error_msg}')
        
        # 返回标准化的股票代码（大写）
        return v.upper().strip()
    
    @classmethod
    def validate_stock_symbol_basic(cls, v: str) -> str:
        """基础验证：仅检查格式"""
        return cls.validate_china_stock_symbol(v, ValidationLevel.BASIC)
    
    @classmethod
    def validate_stock_symbol_standard(cls, v: str) -> str:
        """标准验证：检查格式和业务规则"""  
        return cls.validate_china_stock_symbol(v, ValidationLevel.STANDARD)
    
    @classmethod
    def validate_stock_symbol_strict(cls, v: str) -> str:
        """严格验证：完整性检查"""
        return cls.validate_china_stock_symbol(v, ValidationLevel.STRICT)


class PriceDataValidator:
    """
    价格数据验证器类
    
    参考: 金融数据验证最佳实践
    """
    
    @classmethod
    def validate_price_positive(cls, v: Union[str, int, float, Decimal]) -> Decimal:
        """
        验证价格为正数
        
        Args:
            v: 价格值
            
        Returns:
            验证后的Decimal价格
        """
        try:
            # 转换为Decimal
            if isinstance(v, str):
                decimal_value = Decimal(v)
            elif isinstance(v, (int, float)):
                decimal_value = Decimal(str(v))
            elif isinstance(v, Decimal):
                decimal_value = v
            else:
                raise ValueError(f'不支持的价格类型: {type(v)}')
            
            # 检查是否为正数
            if decimal_value <= 0:
                raise ValueError('价格必须为正数')
            
            # 检查精度（最多3位小数）
            if decimal_value.as_tuple().exponent < -3:
                # 四舍五入到3位小数
                decimal_value = decimal_value.quantize(Decimal('0.001'))
            
            return decimal_value
            
        except Exception as e:
            raise ValueError(f'价格格式错误: {str(e)}')
    
    @classmethod
    def validate_price_non_negative(cls, v: Union[str, int, float, Decimal]) -> Decimal:
        """
        验证价格为非负数（允许0）
        """
        try:
            decimal_value = cls.validate_price_positive(v)
            return decimal_value
        except ValueError as e:
            if '价格必须为正数' in str(e):
                # 重新验证，允许0
                try:
                    if isinstance(v, str):
                        decimal_value = Decimal(v)
                    elif isinstance(v, (int, float)):
                        decimal_value = Decimal(str(v))
                    elif isinstance(v, Decimal):
                        decimal_value = v
                    
                    if decimal_value < 0:
                        raise ValueError('价格不能为负数')
                    
                    return decimal_value
                except Exception:
                    pass
            raise e
    
    @classmethod
    def validate_volume_non_negative(cls, v: Union[str, int, float]) -> int:
        """
        验证成交量为非负整数
        
        Args:
            v: 成交量值
            
        Returns:
            验证后的整数成交量
        """
        try:
            # 转换为整数
            if isinstance(v, str):
                int_value = int(float(v))  # 先转float再转int，处理"1000.0"这种情况
            elif isinstance(v, float):
                int_value = int(v)
            elif isinstance(v, int):
                int_value = v
            else:
                raise ValueError(f'不支持的成交量类型: {type(v)}')
            
            # 检查非负
            if int_value < 0:
                raise ValueError('成交量不能为负数')
            
            return int_value
            
        except ValueError:
            raise
        except Exception as e:
            raise ValueError(f'成交量格式错误: {str(e)}')


class DateTimeValidator:
    """
    日期时间验证器类
    
    参考: 中国交易时间标准
    """
    
    @classmethod
    def validate_trade_date(cls, v: Union[str, date, datetime]) -> date:
        """
        验证交易日期
        
        Args:
            v: 日期值
            
        Returns:
            验证后的日期对象
        """
        try:
            # 类型转换
            if isinstance(v, str):
                # 尝试解析日期字符串
                from dateutil import parser
                parsed_dt = parser.parse(v)
                target_date = parsed_dt.date()
            elif isinstance(v, datetime):
                target_date = v.date()
            elif isinstance(v, date):
                target_date = v
            else:
                raise ValueError(f'不支持的日期类型: {type(v)}')
            
            # 日期范围检查
            today = date.today()
            if target_date > today:
                raise ValueError('交易日期不能超过今天')
            
            # 最早支持日期检查
            earliest_date = date(1990, 1, 1)
            if target_date < earliest_date:
                raise ValueError(f'交易日期不能早于 {earliest_date}')
            
            return target_date
            
        except ValueError:
            raise
        except Exception as e:
            raise ValueError(f'日期格式错误: {str(e)}')
    
    @classmethod
    def validate_datetime_china_tz(cls, v: Union[str, datetime]) -> datetime:
        """
        验证并转换为中国时区时间
        
        Args:
            v: 时间值
            
        Returns:
            中国时区的datetime对象
        """
        try:
            import pytz
            china_tz = pytz.timezone('Asia/Shanghai')
            
            if isinstance(v, str):
                from dateutil import parser
                parsed_dt = parser.parse(v)
                if parsed_dt.tzinfo is None:
                    # 无时区信息，假设为中国时区
                    result_dt = china_tz.localize(parsed_dt)
                else:
                    # 有时区信息，转换为中国时区
                    result_dt = parsed_dt.astimezone(china_tz)
            elif isinstance(v, datetime):
                if v.tzinfo is None:
                    result_dt = china_tz.localize(v)
                else:
                    result_dt = v.astimezone(china_tz)
            else:
                raise ValueError(f'不支持的时间类型: {type(v)}')
            
            return result_dt
            
        except Exception as e:
            raise ValueError(f'时间格式错误或时区转换失败: {str(e)}')


class BusinessRuleValidator:
    """
    业务规则验证器类
    
    参考: 量化交易业务逻辑
    """
    
    @classmethod
    def validate_ohlcv_price_relationship(cls, values: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证OHLCV价格关系的合理性
        
        Args:
            values: 包含价格数据的字典
            
        Returns:
            验证后的数据字典
        """
        required_fields = ['open_price', 'high_price', 'low_price', 'close_price']
        
        # 检查必需字段
        missing_fields = [field for field in required_fields if field not in values]
        if missing_fields:
            raise ValueError(f'缺少必需的价格字段: {missing_fields}')
        
        try:
            open_price = values['open_price']
            high_price = values['high_price']
            low_price = values['low_price'] 
            close_price = values['close_price']
            
            # 转换为Decimal进行精确比较
            prices = {
                'open': Decimal(str(open_price)),
                'high': Decimal(str(high_price)),
                'low': Decimal(str(low_price)),
                'close': Decimal(str(close_price))
            }
            
            # 验证最高价
            max_price = max(prices['open'], prices['low'], prices['close'])
            if prices['high'] < max_price:
                raise ValueError(f'最高价 {prices["high"]} 不能低于其他价格的最大值 {max_price}')
            
            # 验证最低价
            min_price = min(prices['open'], prices['high'], prices['close'])
            if prices['low'] > min_price:
                raise ValueError(f'最低价 {prices["low"]} 不能高于其他价格的最小值 {min_price}')
            
            return values
            
        except ValueError:
            raise
        except Exception as e:
            raise ValueError(f'价格关系验证失败: {str(e)}')
    
    @classmethod
    def validate_price_change_reasonable(cls, values: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证价格变化的合理性（防止异常数据）
        
        Args:
            values: 包含价格数据的字典
            
        Returns:
            验证后的数据字典
        """
        if 'close_price' not in values or 'pre_close' not in values:
            return values
        
        if values['pre_close'] is None or values['pre_close'] == 0:
            return values
        
        try:
            close_price = Decimal(str(values['close_price']))
            pre_close = Decimal(str(values['pre_close']))
            
            # 计算涨跌幅
            change_pct = abs(close_price - pre_close) / pre_close * 100
            
            # 中国A股单日涨跌幅限制（一般为10%，ST股票为5%）
            max_change_pct = Decimal('20')  # 设置为20%作为异常数据检查阈值
            
            if change_pct > max_change_pct:
                raise ValueError(f'单日涨跌幅 {change_pct:.2f}% 超过合理范围 ({max_change_pct}%)')
            
            return values
            
        except ValueError:
            raise
        except Exception as e:
            raise ValueError(f'价格变化合理性验证失败: {str(e)}')


# 通用验证器函数
def create_range_validator(
    min_value: Optional[Union[int, float, Decimal]] = None,
    max_value: Optional[Union[int, float, Decimal]] = None,
    field_name: str = "值"
) -> Callable:
    """
    创建范围验证器
    
    Args:
        min_value: 最小值
        max_value: 最大值  
        field_name: 字段名称（用于错误信息）
        
    Returns:
        验证器函数
    """
    def validator_func(v: Union[int, float, Decimal]) -> Union[int, float, Decimal]:
        try:
            # 转换为合适的类型
            if isinstance(v, str):
                if '.' in v:
                    numeric_value = Decimal(v)
                else:
                    numeric_value = int(v)
            else:
                numeric_value = v
            
            # 范围检查
            if min_value is not None and numeric_value < min_value:
                raise ValueError(f'{field_name} {numeric_value} 不能小于 {min_value}')
            
            if max_value is not None and numeric_value > max_value:
                raise ValueError(f'{field_name} {numeric_value} 不能大于 {max_value}')
            
            return numeric_value
            
        except ValueError:
            raise
        except Exception as e:
            raise ValueError(f'{field_name} 验证失败: {str(e)}')
    
    return validator_func


def create_regex_validator(pattern: str, error_message: str) -> Callable:
    """
    创建正则表达式验证器
    
    Args:
        pattern: 正则表达式模式
        error_message: 错误消息
        
    Returns:
        验证器函数
    """
    compiled_pattern = re.compile(pattern)
    
    def validator_func(v: str) -> str:
        if not isinstance(v, str):
            raise ValueError('值必须为字符串类型')
        
        if not compiled_pattern.match(v):
            raise ValueError(error_message)
        
        return v.strip()
    
    return validator_func


# 异步验证器支持
class AsyncValidatorMixin:
    """
    异步验证器混入类
    
    参考: 原项目异步编程标准
    """
    
    @staticmethod
    async def async_validate_external_data(
        v: Any,
        validation_func: Callable,
        timeout: float = 5.0
    ) -> Any:
        """
        异步外部数据验证
        
        Args:
            v: 待验证的值
            validation_func: 验证函数
            timeout: 超时时间
            
        Returns:
            验证后的值
        """
        try:
            result = await asyncio.wait_for(
                asyncio.get_event_loop().run_in_executor(
                    None, validation_func, v
                ),
                timeout=timeout
            )
            return result
        except asyncio.TimeoutError:
            raise ValueError('验证超时')
        except Exception as e:
            raise ValueError(f'异步验证失败: {str(e)}')


# 预定义验证器实例
stock_symbol_basic = StockSymbolValidator.validate_stock_symbol_basic
stock_symbol_standard = StockSymbolValidator.validate_stock_symbol_standard
stock_symbol_strict = StockSymbolValidator.validate_stock_symbol_strict

price_positive = PriceDataValidator.validate_price_positive
price_non_negative = PriceDataValidator.validate_price_non_negative
volume_non_negative = PriceDataValidator.validate_volume_non_negative

trade_date = DateTimeValidator.validate_trade_date
datetime_china_tz = DateTimeValidator.validate_datetime_china_tz

ohlcv_price_relationship = BusinessRuleValidator.validate_ohlcv_price_relationship
price_change_reasonable = BusinessRuleValidator.validate_price_change_reasonable

# 常用范围验证器
percentage_validator = create_range_validator(0, 100, "百分比")
positive_integer_validator = create_range_validator(1, None, "正整数")
non_negative_integer_validator = create_range_validator(0, None, "非负整数")

# 常用正则验证器
phone_validator = create_regex_validator(
    r'^1[3-9]\d{9}$', 
    '手机号码格式不正确'
)
email_validator = create_regex_validator(
    r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$',
    '邮箱格式不正确'
)


# 导出主要验证器类和函数 - 遵循DRY原则，统一验证器接口
__all__ = [
    # 验证器类
    "StockSymbolValidator",
    "PriceDataValidator", 
    "DateTimeValidator",
    "BusinessRuleValidator",
    "AsyncValidatorMixin",
    
    # 验证器工厂函数
    "create_range_validator",
    "create_regex_validator",
    
    # 预定义验证器
    "stock_symbol_basic",
    "stock_symbol_standard", 
    "stock_symbol_strict",
    "price_positive",
    "price_non_negative",
    "volume_non_negative",
    "trade_date",
    "datetime_china_tz",
    "ohlcv_price_relationship",
    "price_change_reasonable",
    "percentage_validator",
    "positive_integer_validator",
    "non_negative_integer_validator",
    "phone_validator",
    "email_validator"
]