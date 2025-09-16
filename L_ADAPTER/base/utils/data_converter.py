"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: 数据格式转换器
Dependencies: pandas、pydantic、typing、decimal
Status: Development

Description:
    数据格式转换器，负责将第三方量化库的数据格式转换为系统标准格式。
    支持AKShare、Tushare、QMT、CZSC等主流库的数据转换。

Change History:
- v1.0 (2025-08-28): 初始版本，实现通用数据转换功能
"""

import logging
import pandas as pd
from datetime import datetime, date
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List, Optional, Type, TypeVar, Union, Callable
from L_ADAPTER.base.models.data_schemas import (
    StandardDataModel,
    StandardStockData,
    StandardKlineData, 
    StandardSignal,
    StandardOrder,
    StandardPosition,
    StandardTick,
    StandardFinancial,
    DataSource
)
from L_ADAPTER.base.exceptions.conversion_exceptions import (
    ConversionError,
    ValidationError,
    DataFormatError,
    MappingError,
    TypeConversionError
)

T = TypeVar('T', bound=StandardDataModel)
logger = logging.getLogger(__name__)


class FieldMapping:
    """字段映射定义"""
    
    def __init__(self, 
                 source_field: str,
                 target_field: str,
                 converter: Optional[Callable[[Any], Any]] = None,
                 required: bool = True,
                 default_value: Any = None):
        self.source_field = source_field
        self.target_field = target_field  
        self.converter = converter
        self.required = required
        self.default_value = default_value


class DataConverter:
    """数据格式转换器
    
    负责将第三方量化库的数据格式转换为系统标准格式。
    支持灵活的字段映射、类型转换和数据验证。
    """
    
    def __init__(self):
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self._conversion_mappings = self._load_conversion_mappings()
        self._type_converters = self._load_type_converters()
        
        # 统计信息
        self._conversion_stats = {
            'total_conversions': 0,
            'successful_conversions': 0,
            'failed_conversions': 0,
            'conversion_time_total': 0.0
        }
    
    def _load_conversion_mappings(self) -> Dict[str, Dict[str, FieldMapping]]:
        """加载字段映射配置
        
        Returns:
            Dict: 字段映射配置
        """
        return {
            # AKShare 股票数据映射
            'akshare_stock': {
                'symbol': FieldMapping('代码', 'symbol', self._convert_akshare_symbol),
                'name': FieldMapping('名称', 'name'),
                'open': FieldMapping('开盘', 'open', self._to_decimal),
                'high': FieldMapping('最高', 'high', self._to_decimal), 
                'low': FieldMapping('最低', 'low', self._to_decimal),
                'close': FieldMapping('收盘', 'close', self._to_decimal),
                'volume': FieldMapping('成交量', 'volume', self._to_int),
                'amount': FieldMapping('成交额', 'amount', self._to_decimal, required=False)
            },
            
            # Tushare 股票数据映射
            'tushare_stock': {
                'symbol': FieldMapping('ts_code', 'symbol', self._convert_tushare_symbol),
                'name': FieldMapping('name', 'name'),
                'open': FieldMapping('open', 'open', self._to_decimal),
                'high': FieldMapping('high', 'high', self._to_decimal),
                'low': FieldMapping('low', 'low', self._to_decimal),
                'close': FieldMapping('close', 'close', self._to_decimal),
                'volume': FieldMapping('vol', 'volume', self._to_int),
                'amount': FieldMapping('amount', 'amount', self._to_decimal)
            },
            
            # QMT 股票数据映射
            'qmt_stock': {
                'symbol': FieldMapping('stock_code', 'symbol'),
                'name': FieldMapping('stock_name', 'name'),
                'open': FieldMapping('open', 'open', self._to_decimal),
                'high': FieldMapping('high', 'high', self._to_decimal),
                'low': FieldMapping('low', 'low', self._to_decimal), 
                'close': FieldMapping('close', 'close', self._to_decimal),
                'volume': FieldMapping('volume', 'volume', self._to_int),
                'amount': FieldMapping('amount', 'amount', self._to_decimal)
            }
        }
    
    def _load_type_converters(self) -> Dict[str, Callable]:
        """加载类型转换器
        
        Returns:
            Dict: 类型转换器映射
        """
        return {
            'decimal': self._to_decimal,
            'int': self._to_int,
            'float': self._to_float,
            'string': self._to_string,
            'datetime': self._to_datetime,
            'date': self._to_date,
            'bool': self._to_bool
        }
    
    # ============ 主要转换方法 ============
    
    async def convert_akshare_stock_data(self, 
                                       data: Union[pd.DataFrame, Dict[str, Any], List[Dict]],
                                       symbol: Optional[str] = None) -> List[StandardStockData]:
        """转换AKShare股票数据
        
        Args:
            data: AKShare原始数据
            symbol: 股票代码(如果数据中不包含)
            
        Returns:
            List[StandardStockData]: 标准股票数据列表
        """
        try:
            if isinstance(data, pd.DataFrame):
                return await self._convert_dataframe_to_stock_data(
                    data, 'akshare_stock', symbol
                )
            elif isinstance(data, dict):
                return [await self._convert_dict_to_stock_data(
                    data, 'akshare_stock', symbol
                )]
            elif isinstance(data, list):
                results = []
                for item in data:
                    converted = await self._convert_dict_to_stock_data(
                        item, 'akshare_stock', symbol
                    )
                    results.append(converted)
                return results
            else:
                raise DataFormatError(
                    expected_format="DataFrame/Dict/List",
                    actual_format=str(type(data)),
                    source_data=data
                )
                
        except Exception as e:
            self._record_conversion_failure()
            self.logger.error(f"AKShare股票数据转换失败: {e}")
            raise ConversionError(f"AKShare数据转换失败: {e}") from e
    
    async def convert_tushare_stock_data(self, 
                                       data: pd.DataFrame,
                                       symbol: Optional[str] = None) -> List[StandardStockData]:
        """转换Tushare股票数据
        
        Args:
            data: Tushare原始数据(DataFrame)
            symbol: 股票代码
            
        Returns:
            List[StandardStockData]: 标准股票数据列表
        """
        try:
            return await self._convert_dataframe_to_stock_data(
                data, 'tushare_stock', symbol
            )
        except Exception as e:
            self._record_conversion_failure()
            raise ConversionError(f"Tushare数据转换失败: {e}") from e
    
    async def convert_qmt_stock_data(self, 
                                   data: Union[Dict, List[Dict]],
                                   symbol: Optional[str] = None) -> List[StandardStockData]:
        """转换QMT股票数据
        
        Args:
            data: QMT原始数据
            symbol: 股票代码
            
        Returns:
            List[StandardStockData]: 标准股票数据列表
        """
        try:
            if isinstance(data, dict):
                return [await self._convert_dict_to_stock_data(
                    data, 'qmt_stock', symbol
                )]
            elif isinstance(data, list):
                results = []
                for item in data:
                    converted = await self._convert_dict_to_stock_data(
                        item, 'qmt_stock', symbol
                    )
                    results.append(converted)
                return results
            else:
                raise DataFormatError(
                    expected_format="Dict/List",
                    actual_format=str(type(data)),
                    source_data=data
                )
        except Exception as e:
            self._record_conversion_failure()
            raise ConversionError(f"QMT数据转换失败: {e}") from e
    
    # ============ 核心转换逻辑 ============
    
    async def _convert_dataframe_to_stock_data(self, 
                                             df: pd.DataFrame,
                                             mapping_key: str,
                                             symbol: Optional[str] = None) -> List[StandardStockData]:
        """转换DataFrame为标准股票数据
        
        Args:
            df: 源DataFrame
            mapping_key: 映射键
            symbol: 股票代码
            
        Returns:
            List[StandardStockData]: 转换结果
        """
        results = []
        mappings = self._conversion_mappings.get(mapping_key, {})
        
        for idx, row in df.iterrows():
            try:
                # 转换单行数据
                converted_data = await self._apply_field_mappings(
                    row.to_dict(), mappings, symbol
                )
                
                # 创建标准模型
                stock_data = StandardStockData(**converted_data)
                results.append(stock_data)
                
            except Exception as e:
                self.logger.warning(f"跳过无效数据行 {idx}: {e}")
                continue
        
        self._record_conversion_success(len(results))
        return results
    
    async def _convert_dict_to_stock_data(self, 
                                        data: Dict[str, Any],
                                        mapping_key: str,
                                        symbol: Optional[str] = None) -> StandardStockData:
        """转换字典为标准股票数据
        
        Args:
            data: 源数据字典
            mapping_key: 映射键
            symbol: 股票代码
            
        Returns:
            StandardStockData: 转换结果
        """
        mappings = self._conversion_mappings.get(mapping_key, {})
        
        # 应用字段映射
        converted_data = await self._apply_field_mappings(data, mappings, symbol)
        
        # 创建标准模型
        stock_data = StandardStockData(**converted_data)
        self._record_conversion_success(1)
        
        return stock_data
    
    async def _apply_field_mappings(self, 
                                  source_data: Dict[str, Any],
                                  mappings: Dict[str, FieldMapping],
                                  symbol: Optional[str] = None) -> Dict[str, Any]:
        """应用字段映射
        
        Args:
            source_data: 源数据
            mappings: 字段映射配置
            symbol: 股票代码
            
        Returns:
            Dict[str, Any]: 映射后的数据
        """
        result = {}
        
        # 添加固定字段
        result['source'] = DataSource.AKSHARE  # 根据mapping_key确定
        result['timestamp'] = datetime.now()
        
        if symbol:
            result['symbol'] = symbol
        
        # 应用字段映射
        for target_field, mapping in mappings.items():
            try:
                # 获取源字段值
                source_value = source_data.get(mapping.source_field)
                
                if source_value is None:
                    if mapping.required:
                        raise MissingFieldError(
                            required_field=mapping.source_field,
                            source_data=source_data,
                            target_type="StandardStockData"
                        )
                    else:
                        # 使用默认值
                        result[target_field] = mapping.default_value
                        continue
                
                # 应用转换器
                if mapping.converter:
                    converted_value = mapping.converter(source_value)
                else:
                    converted_value = source_value
                
                result[target_field] = converted_value
                
            except Exception as e:
                raise MappingError(
                    source_field=mapping.source_field,
                    target_field=target_field,
                    mapping_type=mapping_key,
                    source_data=source_data
                ) from e
        
        return result
    
    # ============ 类型转换器 ============
    
    def _to_decimal(self, value: Any) -> Decimal:
        """转换为Decimal类型"""
        if value is None:
            return Decimal('0')
        
        try:
            if isinstance(value, str):
                # 清理字符串中的特殊字符
                cleaned = value.replace(',', '').replace(' ', '').replace('%', '')
                return Decimal(cleaned)
            return Decimal(str(value))
        except (InvalidOperation, ValueError) as e:
            raise TypeConversionError(
                field_name='unknown',
                source_value=value,
                source_type=type(value).__name__,
                target_type='Decimal',
                conversion_error=str(e)
            )
    
    def _to_int(self, value: Any) -> int:
        """转换为int类型"""
        if value is None:
            return 0
        
        try:
            if isinstance(value, str):
                cleaned = value.replace(',', '').replace(' ', '')
                return int(float(cleaned))  # 先转float再转int，处理小数字符串
            return int(value)
        except (ValueError, TypeError) as e:
            raise TypeConversionError(
                field_name='unknown',
                source_value=value,
                source_type=type(value).__name__,
                target_type='int',
                conversion_error=str(e)
            )
    
    def _to_float(self, value: Any) -> float:
        """转换为float类型"""
        if value is None:
            return 0.0
        
        try:
            if isinstance(value, str):
                cleaned = value.replace(',', '').replace(' ', '').replace('%', '')
                return float(cleaned)
            return float(value)
        except (ValueError, TypeError) as e:
            raise TypeConversionError(
                field_name='unknown',
                source_value=value,
                source_type=type(value).__name__,
                target_type='float',
                conversion_error=str(e)
            )
    
    def _to_string(self, value: Any) -> str:
        """转换为string类型"""
        if value is None:
            return ""
        return str(value).strip()
    
    def _to_datetime(self, value: Any) -> datetime:
        """转换为datetime类型"""
        if value is None:
            return datetime.now()
        
        try:
            if isinstance(value, datetime):
                return value
            elif isinstance(value, date):
                return datetime.combine(value, datetime.min.time())
            elif isinstance(value, str):
                # 尝试多种日期格式
                formats = [
                    '%Y-%m-%d %H:%M:%S',
                    '%Y-%m-%d',
                    '%Y%m%d',
                    '%Y-%m-%d %H:%M:%S.%f'
                ]
                
                for fmt in formats:
                    try:
                        return datetime.strptime(value, fmt)
                    except ValueError:
                        continue
                
                # 尝试pandas解析
                return pd.to_datetime(value).to_pydatetime()
            
            return datetime.fromtimestamp(float(value))
            
        except Exception as e:
            raise TypeConversionError(
                field_name='unknown',
                source_value=value,
                source_type=type(value).__name__,
                target_type='datetime',
                conversion_error=str(e)
            )
    
    def _to_date(self, value: Any) -> date:
        """转换为date类型"""
        dt = self._to_datetime(value)
        return dt.date()
    
    def _to_bool(self, value: Any) -> bool:
        """转换为bool类型"""
        if value is None:
            return False
        
        if isinstance(value, bool):
            return value
        elif isinstance(value, str):
            return value.lower() in ('true', 'yes', '1', 'on', 'enabled')
        elif isinstance(value, (int, float)):
            return value != 0
        else:
            return bool(value)
    
    # ============ 特殊转换器 ============
    
    def _convert_akshare_symbol(self, symbol: str) -> str:
        """转换AKShare股票代码格式
        
        Args:
            symbol: AKShare股票代码
            
        Returns:
            str: 标准格式股票代码
        """
        if not symbol:
            raise ValueError("股票代码不能为空")
        
        # AKShare可能的格式: '000001', 'sh000001', 'sz000001' 
        symbol = symbol.strip().upper()
        
        if symbol.startswith('SH'):
            return f"{symbol[2:]}.SH"
        elif symbol.startswith('SZ'):
            return f"{symbol[2:]}.SZ"
        elif len(symbol) == 6 and symbol.isdigit():
            # 根据代码前缀判断市场
            if symbol.startswith(('60', '68', '11', '13')):
                return f"{symbol}.SH"
            else:
                return f"{symbol}.SZ"
        else:
            # 尝试解析已有格式
            if '.' in symbol:
                return symbol
            
            raise ValueError(f"无法识别的股票代码格式: {symbol}")
    
    def _convert_tushare_symbol(self, ts_code: str) -> str:
        """转换Tushare股票代码格式
        
        Args:
            ts_code: Tushare股票代码 (格式: 000001.SZ)
            
        Returns:
            str: 标准格式股票代码  
        """
        if not ts_code or '.' not in ts_code:
            raise ValueError(f"无效的Tushare股票代码: {ts_code}")
        
        return ts_code.upper()
    
    # ============ 批量转换 ============
    
    async def batch_convert(self, 
                          data_list: List[Dict[str, Any]],
                          mapping_key: str,
                          target_type: Type[T]) -> List[T]:
        """批量数据转换
        
        Args:
            data_list: 源数据列表
            mapping_key: 映射键
            target_type: 目标类型
            
        Returns:
            List[T]: 转换结果列表
        """
        results = []
        mappings = self._conversion_mappings.get(mapping_key, {})
        
        for i, data in enumerate(data_list):
            try:
                # 应用映射
                converted_data = await self._apply_field_mappings(data, mappings)
                
                # 创建目标实例
                instance = target_type(**converted_data)
                results.append(instance)
                
            except Exception as e:
                self.logger.warning(f"跳过批量转换第 {i} 项: {e}")
                continue
        
        self._record_conversion_success(len(results))
        return results
    
    # ============ 数据验证 ============
    
    async def validate_converted_data(self, data: StandardDataModel) -> bool:
        """验证转换后的数据
        
        Args:
            data: 标准数据模型
            
        Returns:
            bool: 是否验证通过
        """
        try:
            # Pydantic自动验证
            data.model_validate(data.model_dump())
            
            # 自定义业务验证
            if isinstance(data, StandardStockData):
                return self._validate_stock_data(data)
            elif isinstance(data, StandardKlineData):
                return self._validate_kline_data(data)
            
            return True
            
        except Exception as e:
            self.logger.error(f"数据验证失败: {e}")
            return False
    
    def _validate_stock_data(self, data: StandardStockData) -> bool:
        """验证股票数据"""
        # 价格合理性检查
        if not (data.low <= data.open <= data.high and 
               data.low <= data.close <= data.high):
            raise ValidationError(
                field_name='prices',
                field_value={'open': data.open, 'high': data.high, 
                           'low': data.low, 'close': data.close},
                validation_rule='low <= open,close <= high'
            )
        
        # 成交量合理性检查
        if data.volume < 0:
            raise ValidationError(
                field_name='volume',
                field_value=data.volume,
                validation_rule='volume >= 0'
            )
        
        return True
    
    def _validate_kline_data(self, data: StandardKlineData) -> bool:
        """验证K线数据"""
        # 与股票数据类似的验证逻辑
        return self._validate_stock_data(data)
    
    # ============ 统计和监控 ============
    
    def _record_conversion_success(self, count: int) -> None:
        """记录转换成功"""
        self._conversion_stats['total_conversions'] += count
        self._conversion_stats['successful_conversions'] += count
    
    def _record_conversion_failure(self) -> None:
        """记录转换失败"""
        self._conversion_stats['total_conversions'] += 1
        self._conversion_stats['failed_conversions'] += 1
    
    def get_conversion_stats(self) -> Dict[str, Any]:
        """获取转换统计信息
        
        Returns:
            Dict[str, Any]: 统计信息
        """
        total = self._conversion_stats['total_conversions']
        success_rate = (self._conversion_stats['successful_conversions'] / total 
                       if total > 0 else 1.0)
        
        return {
            **self._conversion_stats,
            'success_rate': success_rate,
            'avg_conversion_time': (
                self._conversion_stats['conversion_time_total'] / total
                if total > 0 else 0.0
            )
        }
    
    # ============ 配置管理 ============
    
    def add_custom_mapping(self, 
                         mapping_key: str,
                         field_mappings: Dict[str, FieldMapping]) -> None:
        """添加自定义字段映射
        
        Args:
            mapping_key: 映射键
            field_mappings: 字段映射配置
        """
        self._conversion_mappings[mapping_key] = field_mappings
        self.logger.info(f"添加自定义映射: {mapping_key}")
    
    def add_custom_converter(self, 
                           name: str,
                           converter: Callable[[Any], Any]) -> None:
        """添加自定义类型转换器
        
        Args:
            name: 转换器名称
            converter: 转换器函数
        """
        self._type_converters[name] = converter
        self.logger.info(f"添加自定义转换器: {name}")
    
    def get_supported_mappings(self) -> List[str]:
        """获取支持的映射类型
        
        Returns:
            List[str]: 支持的映射键列表
        """
        return list(self._conversion_mappings.keys())