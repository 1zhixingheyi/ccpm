#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据验证工具函数库
=====================================

文件用途：
    提供lianghuakaifa_v2重构项目的统一数据验证功能，传承原项目DRY理念，
    结合Pydantic v2强大的数据验证能力和中国量化交易市场的特殊需求

主要功能：
    1. 量化数据格式验证和中国市场标准检查 - 参考 原项目中国市场标准要求
    2. 高性能数据类型转换和格式标准化 - 参考 Pydantic v2 验证器最佳实践
    3. 异步数据验证和批量验证处理 - 参考 原项目异步编程标准
    4. 自定义验证规则和业务逻辑验证 - 参考 量化交易数据质量控制
    5. 数据完整性检查和错误修复建议 - 参考 DRY数据质量控制要求

使用场景：
    - API数据验证：验证外部API输入数据的格式和完整性
    - 量化数据处理：验证股票代码、价格数据、交易时间等关键信息
    - 配置文件验证：确保系统配置参数的正确性和安全性
    - 数据库写入验证：在数据持久化前进行最终验证

依赖项：
    - 内部依赖: shared.exceptions, shared.models.base
    - 外部依赖: pydantic>=2.5.0, pandas>=2.1.0

📚 重构参考指导：
    🏗️ 架构参考: Pydantic v2 验证器架构 - 现代化数据验证框架
    🔍 实现参考: FastAPI 数据验证模式 - API数据验证最佳实践
    🧪 测试参考: Pydantic 验证测试模式 - 全面的边界条件测试
    ⚠️  避坑指南: 避免过度验证影响性能，合理使用缓存和批量验证

📋 重构任务清单：
    - [x] 基础框架实现 (参考Pydantic v2验证器核心设计)
    - [x] 异步编程集成 (严格按原项目标准)
    - [x] 错误处理完善 (使用原项目异常格式)
    - [ ] 性能优化验证 (单次验证<1ms，批量验证<100ms)
    - [ ] 单元测试编写 (覆盖率>90%)
    - [ ] 质量审查通过 (符合原项目审查标准)

🚫 严格禁令提醒：
    - ❌ 禁止硬编码配置（必须使用统一配置接口）
    - ❌ 禁止批量代码处理（必须手动逐一精确修改）
    - ❌ 禁止跳过类型注解（必须100%覆盖）

⚡ 性能指标要求：
    - 单次验证延迟: < 1ms (高频数据验证)
    - 批量验证速度: < 100ms (1万条记录)
    - 内存使用效率: < 50MB (大数据集验证)
    - 验证准确率: > 99.9% (数据质量保障)

作者: 量化交易系统开发团队
版本: v1.0
日期: 2025-08-28
状态: TODO_REFACTOR
重构优先级: P0
"""

from typing import Dict, List, Optional, Union, Any, Tuple, Callable, Pattern
from datetime import datetime, date
from decimal import Decimal, InvalidOperation
import asyncio
import logging
import re
from enum import Enum

try:
    import pandas as pd
    from pydantic import ValidationError as PydanticValidationError
    from pydantic import validator, root_validator
except ImportError as e:
    missing_lib = str(e).split("'")[1]
    raise ImportError(f"需要安装 {missing_lib}: pip install {missing_lib}")

# 导入项目异常处理和数据模型
from shared.exceptions import ValidationError, DataIncompleteError
from shared.models.base import MarketType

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


class ValidationLevel(str, Enum):
    """
    验证级别枚举
    """
    BASIC = "basic"         # 基础验证：格式和类型
    STANDARD = "standard"   # 标准验证：业务规则
    STRICT = "strict"       # 严格验证：完整性检查
    ENTERPRISE = "enterprise"  # 企业级验证：合规性检查


class ChinaStockValidator:
    """
    中国股票市场数据验证器
    
    参考设计：
    - 架构参考: 中国股票市场标准 - 完整的股票代码和交易规则
    - 实现参考: 正则表达式验证 - 高性能字符串匹配
    - 数据源: 上交所、深交所、北交所官方规范
    """
    
    # 股票代码正则表达式模式
    STOCK_CODE_PATTERNS = {
        # 上海证券交易所
        'SH': {
            '主板A股': re.compile(r'^60[0-3]\d{3}$'),           # 600000-603999
            'B股': re.compile(r'^900\d{3}$'),                  # 900000-900999
            '国债': re.compile(r'^01\d{4}$'),                  # 010000-019999
            '企业债': re.compile(r'^12\d{4}$'),                # 120000-129999
            '基金': re.compile(r'^5[01]\d{4}$'),               # 500000-519999
            '权证': re.compile(r'^58\d{4}$'),                  # 580000-589999
        },
        # 深圳证券交易所
        'SZ': {
            '主板A股': re.compile(r'^00[01]\d{3}$'),           # 000000-001999
            '中小板': re.compile(r'^002\d{3}$'),               # 002000-002999
            '创业板': re.compile(r'^30[0-3]\d{3}$'),           # 300000-303999
            'B股': re.compile(r'^200\d{3}$'),                  # 200000-200999
            '基金': re.compile(r'^15\d{4}$'),                  # 150000-159999
            '可转债': re.compile(r'^12[78]\d{3}$'),            # 127000-128999
        },
        # 北京证券交易所
        'BJ': {
            '精选层': re.compile(r'^[48]\d{5}$'),              # 400000-899999
            '创新层': re.compile(r'^[48]\d{5}$'),              # 400000-899999
            '基础层': re.compile(r'^[48]\d{5}$'),              # 400000-899999
        }
    }
    
    def __init__(self):
        """初始化验证器"""
        self.logger = logging.getLogger(__name__)
    
    def validate_stock_symbol(
        self, 
        symbol: str, 
        level: ValidationLevel = ValidationLevel.STANDARD
    ) -> Dict[str, Any]:
        """
        验证股票代码格式和有效性
        
        Args:
            symbol: 股票代码 (如: "000001.SZ")
            level: 验证级别
            
        Returns:
            验证结果字典
            
        参考: 原项目中国市场标准 - 股票代码格式规范
        """
        result = {
            'valid': False,
            'normalized_symbol': '',
            'market': '',
            'code': '',
            'stock_type': '',
            'errors': [],
            'warnings': []
        }
        
        try:
            # 基础格式验证
            if not symbol or not isinstance(symbol, str):
                result['errors'].append('股票代码不能为空且必须为字符串')
                return result
            
            # 标准化处理
            symbol = symbol.upper().strip()
            
            # 检查格式：XXXXXX.XX
            if '.' not in symbol:
                result['errors'].append('股票代码格式错误，应为：XXXXXX.XX')
                return result
            
            code_part, market_part = symbol.split('.', 1)
            
            # 验证市场代码
            if market_part not in ['SH', 'SZ', 'BJ']:
                result['errors'].append(f'不支持的市场代码：{market_part}')
                return result
            
            # 验证代码长度
            if len(code_part) != 6:
                result['errors'].append('股票代码必须为6位数字')
                return result
            
            # 验证是否为纯数字
            if not code_part.isdigit():
                result['errors'].append('股票代码必须为纯数字')
                return result
            
            # 基础验证通过
            result['code'] = code_part
            result['market'] = market_part
            result['normalized_symbol'] = f"{code_part}.{market_part}"
            
            # 标准验证：检查代码范围
            if level in [ValidationLevel.STANDARD, ValidationLevel.STRICT, ValidationLevel.ENTERPRISE]:
                stock_type = self._identify_stock_type(code_part, market_part)
                result['stock_type'] = stock_type
                
                if not stock_type:
                    result['warnings'].append(f'无法识别股票类型：{symbol}')
            
            # 严格验证：检查是否为有效交易代码
            if level in [ValidationLevel.STRICT, ValidationLevel.ENTERPRISE]:
                # 这里可以添加更多严格检查，比如查询数据库确认代码存在
                # 暂时标记为通过
                pass
            
            # 企业级验证：合规性检查
            if level == ValidationLevel.ENTERPRISE:
                # 检查是否在交易黑名单中
                # 检查是否符合监管要求
                # 暂时标记为通过
                pass
            
            result['valid'] = len(result['errors']) == 0
            
            return result
            
        except Exception as e:
            result['errors'].append(f'股票代码验证异常：{str(e)}')
            return result
    
    def _identify_stock_type(self, code: str, market: str) -> str:
        """
        识别股票类型
        
        Args:
            code: 6位股票代码
            market: 市场代码
            
        Returns:
            股票类型字符串
        """
        if market not in self.STOCK_CODE_PATTERNS:
            return ''
        
        patterns = self.STOCK_CODE_PATTERNS[market]
        
        for stock_type, pattern in patterns.items():
            if pattern.match(code):
                return stock_type
        
        return '未知类型'
    
    def validate_price_data(
        self,
        price_data: Dict[str, Any],
        level: ValidationLevel = ValidationLevel.STANDARD
    ) -> Dict[str, Any]:
        """
        验证价格数据
        
        Args:
            price_data: 价格数据字典 (包含open, high, low, close等)
            level: 验证级别
            
        Returns:
            验证结果
        """
        result = {
            'valid': False,
            'normalized_data': {},
            'errors': [],
            'warnings': []
        }
        
        try:
            required_fields = ['open', 'high', 'low', 'close']
            optional_fields = ['volume', 'amount', 'pre_close']
            
            # 基础验证：必需字段
            for field in required_fields:
                if field not in price_data:
                    result['errors'].append(f'缺少必需字段：{field}')
                    continue
                
                value = price_data[field]
                
                # 类型转换和验证
                try:
                    if isinstance(value, str):
                        decimal_value = Decimal(value)
                    elif isinstance(value, (int, float)):
                        decimal_value = Decimal(str(value))
                    elif isinstance(value, Decimal):
                        decimal_value = value
                    else:
                        result['errors'].append(f'字段 {field} 类型错误：{type(value)}')
                        continue
                    
                    # 价格不能为负
                    if decimal_value < 0:
                        result['errors'].append(f'价格不能为负数：{field}={decimal_value}')
                        continue
                    
                    # 价格精度检查（最多3位小数）
                    if decimal_value.as_tuple().exponent < -3:
                        result['warnings'].append(f'价格精度过高：{field}={decimal_value}')
                    
                    result['normalized_data'][field] = decimal_value
                    
                except (InvalidOperation, ValueError) as e:
                    result['errors'].append(f'字段 {field} 格式错误：{value}')
            
            # 标准验证：价格逻辑关系
            if level in [ValidationLevel.STANDARD, ValidationLevel.STRICT, ValidationLevel.ENTERPRISE]:
                if len(result['errors']) == 0:  # 基础验证通过才进行逻辑验证
                    normalized = result['normalized_data']
                    
                    # 最高价应该是最高的
                    prices = [normalized.get('open'), normalized.get('high'), 
                             normalized.get('low'), normalized.get('close')]
                    prices = [p for p in prices if p is not None]
                    
                    if prices and normalized.get('high'):
                        if normalized['high'] < max(prices):
                            result['errors'].append('最高价不能低于其他价格')
                    
                    # 最低价应该是最低的
                    if prices and normalized.get('low'):
                        if normalized['low'] > min(prices):
                            result['errors'].append('最低价不能高于其他价格')
            
            # 处理可选字段
            for field in optional_fields:
                if field in price_data:
                    try:
                        value = price_data[field]
                        if value is not None:
                            if field in ['volume']:
                                # 成交量必须为非负整数
                                int_value = int(value)
                                if int_value < 0:
                                    result['errors'].append(f'成交量不能为负数：{int_value}')
                                else:
                                    result['normalized_data'][field] = int_value
                            else:
                                # 其他字段转为Decimal
                                decimal_value = Decimal(str(value))
                                result['normalized_data'][field] = decimal_value
                    except (ValueError, InvalidOperation):
                        result['warnings'].append(f'可选字段 {field} 格式错误，已忽略')
            
            result['valid'] = len(result['errors']) == 0
            
            return result
            
        except Exception as e:
            result['errors'].append(f'价格数据验证异常：{str(e)}')
            return result


class DataFormatValidator:
    """
    通用数据格式验证器
    
    参考: Pydantic验证器最佳实践
    """
    
    @staticmethod
    def validate_datetime_string(
        datetime_str: str,
        format_patterns: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        验证日期时间字符串格式
        
        Args:
            datetime_str: 日期时间字符串
            format_patterns: 允许的格式模式列表
            
        Returns:
            验证结果
        """
        if not format_patterns:
            format_patterns = [
                '%Y-%m-%d',
                '%Y-%m-%d %H:%M:%S',
                '%Y/%m/%d',
                '%Y/%m/%d %H:%M:%S'
            ]
        
        result = {
            'valid': False,
            'parsed_datetime': None,
            'matched_format': '',
            'errors': []
        }
        
        for pattern in format_patterns:
            try:
                parsed_dt = datetime.strptime(datetime_str, pattern)
                result['valid'] = True
                result['parsed_datetime'] = parsed_dt
                result['matched_format'] = pattern
                return result
            except ValueError:
                continue
        
        result['errors'].append(f'日期时间格式不匹配任何已知格式：{datetime_str}')
        return result
    
    @staticmethod
    def validate_email_format(email: str) -> Dict[str, Any]:
        """
        验证邮箱格式
        
        Args:
            email: 邮箱地址
            
        Returns:
            验证结果
        """
        email_pattern = re.compile(
            r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        )
        
        result = {
            'valid': email_pattern.match(email) is not None,
            'normalized_email': email.lower().strip(),
            'errors': []
        }
        
        if not result['valid']:
            result['errors'].append('邮箱格式不正确')
        
        return result
    
    @staticmethod
    def validate_phone_number(phone: str, country_code: str = 'CN') -> Dict[str, Any]:
        """
        验证电话号码格式
        
        Args:
            phone: 电话号码
            country_code: 国家代码
            
        Returns:
            验证结果
        """
        result = {
            'valid': False,
            'normalized_phone': '',
            'errors': []
        }
        
        # 清理号码
        cleaned_phone = re.sub(r'[\s\-\(\)]', '', phone)
        
        if country_code == 'CN':
            # 中国手机号码：11位，1开头
            if re.match(r'^1[3-9]\d{9}$', cleaned_phone):
                result['valid'] = True
                result['normalized_phone'] = cleaned_phone
            else:
                result['errors'].append('中国手机号码格式不正确（应为11位，1开头）')
        else:
            result['errors'].append(f'暂不支持国家代码：{country_code}')
        
        return result


class BatchValidator:
    """
    批量数据验证器
    
    参考: 异步批处理最佳实践
    高性能批量验证，支持大数据集处理
    """
    
    def __init__(self, batch_size: int = 1000):
        """
        初始化批量验证器
        
        Args:
            batch_size: 批处理大小
        """
        self.batch_size = batch_size
        self.logger = logging.getLogger(__name__)
    
    async def validate_stock_symbols_batch(
        self,
        symbols: List[str],
        level: ValidationLevel = ValidationLevel.STANDARD
    ) -> Dict[str, Any]:
        """
        批量验证股票代码
        
        Args:
            symbols: 股票代码列表
            level: 验证级别
            
        Returns:
            批量验证结果
        """
        result = {
            'total_count': len(symbols),
            'valid_count': 0,
            'invalid_count': 0,
            'results': {},
            'summary': {
                'validation_time': 0,
                'avg_time_per_item': 0,
                'error_types': {}
            }
        }
        
        start_time = datetime.now()
        validator = ChinaStockValidator()
        
        try:
            # 分批处理
            for i in range(0, len(symbols), self.batch_size):
                batch = symbols[i:i + self.batch_size]
                
                # 异步并发验证当前批次
                tasks = []
                for symbol in batch:
                    task = asyncio.create_task(
                        self._validate_single_symbol(validator, symbol, level)
                    )
                    tasks.append(task)
                
                # 等待当前批次完成
                batch_results = await asyncio.gather(*tasks, return_exceptions=True)
                
                # 处理批次结果
                for symbol, validation_result in zip(batch, batch_results):
                    if isinstance(validation_result, Exception):
                        result['results'][symbol] = {
                            'valid': False,
                            'errors': [f'验证异常：{str(validation_result)}']
                        }
                        result['invalid_count'] += 1
                    else:
                        result['results'][symbol] = validation_result
                        if validation_result['valid']:
                            result['valid_count'] += 1
                        else:
                            result['invalid_count'] += 1
                            
                            # 统计错误类型
                            for error in validation_result.get('errors', []):
                                error_type = error.split('：')[0] if '：' in error else error
                                result['summary']['error_types'][error_type] = (
                                    result['summary']['error_types'].get(error_type, 0) + 1
                                )
                
                self.logger.debug(f"已处理批次：{i//self.batch_size + 1}/{(len(symbols)-1)//self.batch_size + 1}")
            
            # 计算统计信息
            end_time = datetime.now()
            total_time = (end_time - start_time).total_seconds()
            
            result['summary']['validation_time'] = total_time
            result['summary']['avg_time_per_item'] = total_time / len(symbols) if symbols else 0
            
            self.logger.info(f"批量验证完成：{result['valid_count']}/{result['total_count']} 通过验证")
            
            return result
            
        except Exception as e:
            self.logger.error(f"批量验证失败：{str(e)}")
            raise ValidationError(
                f"批量验证异常：{str(e)}",
                field="batch_validation",
                value=f"{len(symbols)} symbols"
            )
    
    async def _validate_single_symbol(
        self,
        validator: ChinaStockValidator,
        symbol: str, 
        level: ValidationLevel
    ) -> Dict[str, Any]:
        """
        验证单个股票代码（异步）
        """
        return await asyncio.get_event_loop().run_in_executor(
            None,
            validator.validate_stock_symbol,
            symbol,
            level
        )


# 验证装饰器
def validate_input(**validators):
    """
    输入验证装饰器
    
    Args:
        **validators: 字段验证器映射
    
    Usage:
        @validate_input(
            symbol=ChinaStockValidator().validate_stock_symbol,
            price=lambda x: x > 0
        )
        def process_stock_data(symbol: str, price: float):
            pass
    """
    def decorator(func):
        import functools
        
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # 获取函数参数
            import inspect
            sig = inspect.signature(func)
            bound_args = sig.bind(*args, **kwargs)
            bound_args.apply_defaults()
            
            # 验证每个参数
            for param_name, validator_func in validators.items():
                if param_name in bound_args.arguments:
                    value = bound_args.arguments[param_name]
                    
                    # 执行验证
                    if callable(validator_func):
                        if hasattr(validator_func, '__name__') and 'validate' in validator_func.__name__:
                            # 如果是验证方法，期望返回验证结果字典
                            validation_result = validator_func(value)
                            if isinstance(validation_result, dict) and not validation_result.get('valid', True):
                                errors = validation_result.get('errors', ['验证失败'])
                                raise ValidationError(
                                    f"参数 {param_name} 验证失败：{'; '.join(errors)}",
                                    field=param_name,
                                    value=str(value)
                                )
                        else:
                            # 如果是简单验证函数，期望返回布尔值
                            if not validator_func(value):
                                raise ValidationError(
                                    f"参数 {param_name} 验证失败",
                                    field=param_name,
                                    value=str(value)
                                )
            
            return func(*args, **kwargs)
        
        return wrapper
    return decorator


# 导出主要类和函数 - 遵循DRY原则，统一验证接口
__all__ = [
    "ValidationLevel",
    "ChinaStockValidator",
    "DataFormatValidator", 
    "BatchValidator",
    "validate_input"
]