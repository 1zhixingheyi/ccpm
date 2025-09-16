#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: data_quality_validator.py  
Author: 多专家决策系统 - 数据质量专家
Created: 2025-09-01
Version: 1.0.0

Description:
    A股市场数据质量验证器
    对从各数据源获取的数据进行质量检查、清洗和验证
    
Validation Categories:
    - 数据完整性验证 (字段完整、非空检查)
    - 数据合理性验证 (数值范围、逻辑关系)
    - 数据一致性验证 (跨源数据对比)
    - 数据重复性验证 (去重处理)
    - 数据格式验证 (日期格式、代码格式)
"""

import logging
from datetime import datetime, date
from typing import List, Dict, Any, Tuple, Optional
from decimal import Decimal, InvalidOperation
import re
import pandas as pd
from dataclasses import dataclass

from config.data_download_config import get_config, DataQualityConfig


@dataclass
class ValidationResult:
    """验证结果"""
    is_valid: bool
    valid_data: List[Dict[str, Any]]
    invalid_data: List[Dict[str, Any]]
    errors: List[str]
    warnings: List[str]
    stats: Dict[str, Any]


class DataQualityValidator:
    """数据质量验证器"""
    
    def __init__(self):
        """初始化验证器"""
        self.logger = logging.getLogger(__name__)
        self.config: DataQualityConfig = get_config().data_quality
        
        # 股票代码正则模式
        self.stock_code_pattern = re.compile(r'^[0-9]{6}\.(SH|SZ|BJ)$')
        
        # 日期格式模式
        self.date_patterns = [
            r'^\d{4}-\d{2}-\d{2}$',      # YYYY-MM-DD
            r'^\d{4}/\d{2}/\d{2}$',      # YYYY/MM/DD  
            r'^\d{8}$',                   # YYYYMMDD
            r'^\d{4}\d{2}\d{2}$'         # YYYYMMDD
        ]
    
    # ==================== 龙虎榜数据验证 ====================
    
    async def validate_lhb_detail_data(self, data: List[Dict[str, Any]]) -> ValidationResult:
        """验证龙虎榜明细数据
        
        Args:
            data: 原始龙虎榜数据列表
            
        Returns:
            ValidationResult: 验证结果
        """
        self.logger.info(f"开始验证龙虎榜明细数据，共{len(data)}条记录")
        
        valid_data = []
        invalid_data = []
        errors = []
        warnings = []
        
        for i, record in enumerate(data):
            try:
                # 基础字段完整性检查
                field_validation = self._validate_required_fields(
                    record, self.config.required_lhb_fields, f"龙虎榜记录{i}"
                )
                
                if not field_validation[0]:
                    errors.extend(field_validation[1])
                    invalid_data.append(record)
                    continue
                
                # 股票代码格式验证
                if not self._validate_stock_code(record.get('symbol', '')):
                    errors.append(f"龙虎榜记录{i}: 股票代码格式无效 - {record.get('symbol', '')}")
                    invalid_data.append(record)
                    continue
                
                # 交易日期验证
                if not self._validate_trade_date(record.get('trade_date')):
                    errors.append(f"龙虎榜记录{i}: 交易日期格式无效 - {record.get('trade_date')}")
                    invalid_data.append(record)
                    continue
                
                # 数值范围验证
                lhb_net_amount = self._safe_convert_to_float(record.get('lhb_net_amount', 0))
                if lhb_net_amount is not None:
                    if not (self.config.min_lhb_net_amount <= abs(lhb_net_amount) <= self.config.max_lhb_net_amount):
                        warnings.append(f"龙虎榜记录{i}: 净买额超出合理范围 - {lhb_net_amount}万元")
                
                # 逻辑关系验证
                lhb_buy = self._safe_convert_to_float(record.get('lhb_buy_amount', 0))
                lhb_sell = self._safe_convert_to_float(record.get('lhb_sell_amount', 0))
                
                if lhb_buy is not None and lhb_sell is not None and lhb_net_amount is not None:
                    calculated_net = lhb_buy - lhb_sell
                    if abs(calculated_net - lhb_net_amount) > 0.01:  # 允许0.01万元误差
                        warnings.append(f"龙虎榜记录{i}: 买卖金额计算不一致")
                
                # 数据清洗和标准化
                cleaned_record = self._clean_lhb_record(record)
                valid_data.append(cleaned_record)
                
            except Exception as e:
                errors.append(f"龙虎榜记录{i}验证异常: {e}")
                invalid_data.append(record)
                continue
        
        # 去重处理
        valid_data = self._deduplicate_data(
            valid_data, self.config.duplicate_check_fields.get('lhb_detail', ['symbol', 'trade_date'])
        )
        
        result = ValidationResult(
            is_valid=len(valid_data) > 0,
            valid_data=valid_data,
            invalid_data=invalid_data,
            errors=errors,
            warnings=warnings,
            stats={
                'total_records': len(data),
                'valid_records': len(valid_data),
                'invalid_records': len(invalid_data),
                'error_count': len(errors),
                'warning_count': len(warnings),
                'validation_rate': len(valid_data) / len(data) * 100 if data else 0
            }
        )
        
        self.logger.info(f"龙虎榜数据验证完成: 有效{len(valid_data)}条，无效{len(invalid_data)}条")
        return result
    
    async def validate_lhb_stock_statistics_data(self, data: List[Dict[str, Any]]) -> ValidationResult:
        """验证龙虎榜股票统计数据"""
        self.logger.info(f"开始验证龙虎榜股票统计数据，共{len(data)}条记录")
        
        valid_data = []
        invalid_data = []
        errors = []
        warnings = []
        
        required_fields = ['symbol', 'name', 'period_start', 'period_end']
        
        for i, record in enumerate(data):
            try:
                # 基础验证
                field_validation = self._validate_required_fields(record, required_fields, f"统计记录{i}")
                if not field_validation[0]:
                    errors.extend(field_validation[1])
                    invalid_data.append(record)
                    continue
                
                # 股票代码验证
                if not self._validate_stock_code(record.get('symbol', '')):
                    errors.append(f"统计记录{i}: 股票代码无效")
                    invalid_data.append(record)
                    continue
                
                # 时间期间验证
                start_date = self._parse_date(record.get('period_start'))
                end_date = self._parse_date(record.get('period_end'))
                
                if not start_date or not end_date:
                    errors.append(f"统计记录{i}: 日期格式无效")
                    invalid_data.append(record)
                    continue
                
                if start_date >= end_date:
                    errors.append(f"统计记录{i}: 开始日期应早于结束日期")
                    invalid_data.append(record)
                    continue
                
                # 数据清洗
                cleaned_record = self._clean_lhb_stats_record(record)
                valid_data.append(cleaned_record)
                
            except Exception as e:
                errors.append(f"统计记录{i}验证异常: {e}")
                invalid_data.append(record)
        
        # 去重
        valid_data = self._deduplicate_data(
            valid_data, self.config.duplicate_check_fields.get('lhb_stock_statistics', ['symbol', 'period_start', 'period_end'])
        )
        
        result = ValidationResult(
            is_valid=len(valid_data) > 0,
            valid_data=valid_data,
            invalid_data=invalid_data,
            errors=errors,
            warnings=warnings,
            stats={
                'total_records': len(data),
                'valid_records': len(valid_data),
                'invalid_records': len(invalid_data),
                'validation_rate': len(valid_data) / len(data) * 100 if data else 0
            }
        )
        
        self.logger.info(f"龙虎榜统计数据验证完成: 有效{len(valid_data)}条")
        return result
    
    # ==================== 资金流向数据验证 ====================
    
    async def validate_fund_flow_individual_data(self, data: List[Dict[str, Any]]) -> ValidationResult:
        """验证个股资金流向数据"""
        self.logger.info(f"开始验证个股资金流向数据，共{len(data)}条记录")
        
        valid_data = []
        invalid_data = []
        errors = []
        warnings = []
        
        for i, record in enumerate(data):
            try:
                # 必需字段验证
                field_validation = self._validate_required_fields(
                    record, self.config.required_fund_flow_fields, f"资金流向记录{i}"
                )
                
                if not field_validation[0]:
                    errors.extend(field_validation[1])
                    invalid_data.append(record)
                    continue
                
                # 股票代码验证
                if not self._validate_stock_code(record.get('symbol', '')):
                    errors.append(f"资金流向记录{i}: 股票代码无效")
                    invalid_data.append(record)
                    continue
                
                # 交易日期验证
                if not self._validate_trade_date(record.get('trade_date')):
                    errors.append(f"资金流向记录{i}: 交易日期无效")
                    invalid_data.append(record)
                    continue
                
                # 资金流向数值验证
                main_net_inflow = self._safe_convert_to_float(record.get('main_net_inflow', 0))
                if main_net_inflow is not None:
                    if not (self.config.min_fund_flow_amount <= abs(main_net_inflow) <= self.config.max_fund_flow_amount):
                        warnings.append(f"资金流向记录{i}: 主力净流入超出合理范围 - {main_net_inflow}万元")
                
                # 资金流向逻辑验证
                main_inflow = self._safe_convert_to_float(record.get('main_inflow', 0))
                main_outflow = self._safe_convert_to_float(record.get('main_outflow', 0))
                
                if main_inflow is not None and main_outflow is not None and main_net_inflow is not None:
                    calculated_net = main_inflow - main_outflow
                    if abs(calculated_net - main_net_inflow) > 0.01:
                        warnings.append(f"资金流向记录{i}: 流入流出计算不一致")
                
                # 数据清洗
                cleaned_record = self._clean_fund_flow_record(record)
                valid_data.append(cleaned_record)
                
            except Exception as e:
                errors.append(f"资金流向记录{i}验证异常: {e}")
                invalid_data.append(record)
        
        # 去重
        valid_data = self._deduplicate_data(
            valid_data, self.config.duplicate_check_fields.get('fund_flow_individual', ['symbol', 'trade_date'])
        )
        
        result = ValidationResult(
            is_valid=len(valid_data) > 0,
            valid_data=valid_data,
            invalid_data=invalid_data,
            errors=errors,
            warnings=warnings,
            stats={
                'total_records': len(data),
                'valid_records': len(valid_data),
                'invalid_records': len(invalid_data),
                'validation_rate': len(valid_data) / len(data) * 100 if data else 0
            }
        )
        
        self.logger.info(f"资金流向数据验证完成: 有效{len(valid_data)}条")
        return result
    
    # ==================== 通用验证方法 ====================
    
    def _validate_required_fields(self, record: Dict[str, Any], required_fields: List[str], record_name: str) -> Tuple[bool, List[str]]:
        """验证必需字段"""
        errors = []
        
        for field in required_fields:
            if field not in record or record[field] is None or record[field] == '':
                errors.append(f"{record_name}: 缺少必需字段 '{field}'")
        
        return len(errors) == 0, errors
    
    def _validate_stock_code(self, code: str) -> bool:
        """验证股票代码格式"""
        if not code or not isinstance(code, str):
            return False
        return bool(self.stock_code_pattern.match(code.upper()))
    
    def _validate_trade_date(self, date_value: Any) -> bool:
        """验证交易日期"""
        if date_value is None:
            return False
            
        # 如果是日期对象，直接返回True
        if isinstance(date_value, (date, datetime)):
            return True
        
        # 如果是字符串，尝试解析
        if isinstance(date_value, str):
            return self._parse_date(date_value) is not None
        
        return False
    
    def _parse_date(self, date_str: Any) -> Optional[date]:
        """解析日期字符串"""
        if isinstance(date_str, date):
            return date_str
        if isinstance(date_str, datetime):
            return date_str.date()
            
        if not isinstance(date_str, str):
            return None
        
        # 尝试多种日期格式
        formats = ['%Y-%m-%d', '%Y/%m/%d', '%Y%m%d', '%Y-%m-%d %H:%M:%S']
        
        for fmt in formats:
            try:
                return datetime.strptime(date_str.strip(), fmt).date()
            except ValueError:
                continue
        
        return None
    
    def _safe_convert_to_float(self, value: Any) -> Optional[float]:
        """安全转换为浮点数"""
        if value is None or value == '':
            return None
        
        try:
            if isinstance(value, (int, float)):
                return float(value)
            elif isinstance(value, str):
                # 处理中文数字后缀
                value = value.replace('万', '').replace(',', '').strip()
                return float(value)
            elif isinstance(value, Decimal):
                return float(value)
        except (ValueError, TypeError, InvalidOperation):
            return None
        
        return None
    
    def _deduplicate_data(self, data: List[Dict[str, Any]], key_fields: List[str]) -> List[Dict[str, Any]]:
        """去重处理"""
        if not data or not key_fields:
            return data
        
        seen = set()
        deduplicated = []
        
        for record in data:
            # 创建去重键
            key_values = []
            for field in key_fields:
                value = record.get(field, '')
                if isinstance(value, date):
                    value = value.isoformat()
                elif isinstance(value, datetime):
                    value = value.date().isoformat()
                key_values.append(str(value))
            
            key = '|'.join(key_values)
            
            if key not in seen:
                seen.add(key)
                deduplicated.append(record)
        
        if len(deduplicated) < len(data):
            self.logger.info(f"去重完成: 原{len(data)}条 → 去重后{len(deduplicated)}条")
        
        return deduplicated
    
    # ==================== 数据清洗方法 ====================
    
    def _clean_lhb_record(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """清洗龙虎榜记录"""
        cleaned = record.copy()
        
        # 标准化股票代码
        if 'symbol' in cleaned:
            cleaned['symbol'] = str(cleaned['symbol']).upper().strip()
        
        # 标准化日期
        if 'trade_date' in cleaned:
            parsed_date = self._parse_date(cleaned['trade_date'])
            if parsed_date:
                cleaned['trade_date'] = parsed_date
        
        # 标准化数值字段
        numeric_fields = ['lhb_net_amount', 'lhb_buy_amount', 'lhb_sell_amount', 'close_price', 'change_rate']
        for field in numeric_fields:
            if field in cleaned:
                cleaned[field] = self._safe_convert_to_float(cleaned[field])
        
        return cleaned
    
    def _clean_lhb_stats_record(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """清洗龙虎榜统计记录"""
        cleaned = record.copy()
        
        # 标准化股票代码和名称
        if 'symbol' in cleaned:
            cleaned['symbol'] = str(cleaned['symbol']).upper().strip()
        if 'name' in cleaned:
            cleaned['name'] = str(cleaned['name']).strip()
        
        # 标准化日期
        for date_field in ['period_start', 'period_end']:
            if date_field in cleaned:
                parsed_date = self._parse_date(cleaned[date_field])
                if parsed_date:
                    cleaned[date_field] = parsed_date
        
        return cleaned
    
    def _clean_fund_flow_record(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """清洗资金流向记录"""
        cleaned = record.copy()
        
        # 标准化股票代码
        if 'symbol' in cleaned:
            cleaned['symbol'] = str(cleaned['symbol']).upper().strip()
        
        # 标准化日期  
        if 'trade_date' in cleaned:
            parsed_date = self._parse_date(cleaned['trade_date'])
            if parsed_date:
                cleaned['trade_date'] = parsed_date
        
        # 标准化资金流向数值
        flow_fields = ['main_net_inflow', 'main_inflow', 'main_outflow', 'super_large_net_inflow', 
                      'large_net_inflow', 'medium_net_inflow', 'small_net_inflow']
        for field in flow_fields:
            if field in cleaned:
                cleaned[field] = self._safe_convert_to_float(cleaned[field])
        
        return cleaned


# 全局验证器实例
data_quality_validator = DataQualityValidator()


__all__ = [
    'DataQualityValidator',
    'ValidationResult',
    'data_quality_validator'
]