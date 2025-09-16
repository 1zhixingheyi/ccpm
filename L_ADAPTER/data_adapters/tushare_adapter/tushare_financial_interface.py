#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tushare财务数据适配器
L_ADAPTER层 - Tushare财务接口适配实现

Author: 量化交易系统开发团队
Date: 2025-09-02
Version: 1.0
Purpose: 适配Tushare的4个P1级财务数据接口
"""

import logging
import pandas as pd
import tushare as ts
from typing import Dict, List, Optional, Any
from datetime import datetime
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)

class TushareFinancialInterface(ABC):
    """Tushare财务接口抽象基类"""
    
    @abstractmethod
    async def get_financial_indicators(self, ts_code: str = None, **kwargs) -> pd.DataFrame:
        """获取财务指标数据"""
        pass
    
    @abstractmethod
    async def get_top_list(self, trade_date: str = None, **kwargs) -> pd.DataFrame:
        """获取龙虎榜数据"""
        pass
    
    @abstractmethod
    async def get_announcements(self, ts_code: str = None, **kwargs) -> pd.DataFrame:
        """获取公司公告数据"""
        pass
    
    @abstractmethod
    async def get_trade_calendar(self, **kwargs) -> pd.DataFrame:
        """获取交易日历数据"""
        pass

class TushareFinancialAdapter(TushareFinancialInterface):
    """Tushare财务适配器实现"""
    
    def __init__(self, token: str):
        """初始化Tushare适配器"""
        self.token = token
        self.api = None
        self._initialize_api()
    
    def _initialize_api(self):
        """初始化Tushare API"""
        try:
            ts.set_token(self.token)
            self.api = ts.pro_api()
            logger.info("Tushare API初始化成功")
        except Exception as e:
            logger.error(f"Tushare API初始化失败: {e}")
            raise
    
    async def get_financial_indicators(self, ts_code: str = None, **kwargs) -> pd.DataFrame:
        """
        获取财务指标数据 (fina_indicator接口)
        需要2000积分，用户满足要求
        
        Args:
            ts_code: 股票代码
            period: 报告期 (如 '20240331')  
            start_date: 开始日期
            end_date: 结束日期
            fields: 指定字段
            
        Returns:
            DataFrame: 财务指标数据
        """
        try:
            if not self.api:
                raise Exception("Tushare API未初始化")
            
            params = {}
            if ts_code:
                params['ts_code'] = ts_code
            
            # 处理其他参数
            for key in ['period', 'start_date', 'end_date', 'fields']:
                if key in kwargs:
                    params[key] = kwargs[key]
            
            df = self.api.fina_indicator(**params)
            
            # 数据处理和标准化
            if not df.empty:
                df['data_source'] = 'Tushare'
                df['interface_name'] = '关键财务比率'
                df['fetch_time'] = datetime.now()
                
                # 重要财务比率字段映射
                key_ratios = [
                    'ts_code', 'ann_date', 'end_date', 'eps', 'roe', 'roa',
                    'gross_margin', 'current_ratio', 'debt_to_assets', 'pe',
                    'pb', 'ps', 'revenue_ps', 'bps', 'ocfps'
                ]
                
                # 保留关键字段
                available_cols = [col for col in key_ratios if col in df.columns]
                if available_cols:
                    df = df[available_cols + ['data_source', 'interface_name', 'fetch_time']]
            
            logger.info(f"获取财务指标数据成功: {len(df)} 条记录, 股票: {ts_code}")
            return df
            
        except Exception as e:
            logger.error(f"获取财务指标失败: {e}")
            return pd.DataFrame()
    
    async def get_top_list(self, trade_date: str = None, **kwargs) -> pd.DataFrame:
        """
        获取龙虎榜数据 (top_list接口)
        需要2000积分
        
        Args:
            trade_date: 交易日期 (如 '20240801')
            ts_code: 股票代码
            
        Returns:
            DataFrame: 龙虎榜数据
        """
        try:
            if not self.api:
                raise Exception("Tushare API未初始化")
            
            params = {}
            if trade_date:
                params['trade_date'] = trade_date
            
            # 处理其他参数
            for key in ['ts_code']:
                if key in kwargs:
                    params[key] = kwargs[key]
            
            df = self.api.top_list(**params)
            
            # 数据处理和标准化
            if not df.empty:
                df['data_source'] = 'Tushare'
                df['interface_name'] = '龙虎榜上榜数据'
                df['fetch_time'] = datetime.now()
                
                # 重要龙虎榜字段
                key_fields = [
                    'trade_date', 'ts_code', 'name', 'close', 'pct_change',
                    'turnover_rate', 'amount', 'l_sell', 'l_buy', 'l_amount',
                    'net_amount', 'net_rate', 'amount_rate', 'float_values', 'reason'
                ]
                
                available_cols = [col for col in key_fields if col in df.columns]
                if available_cols:
                    df = df[available_cols + ['data_source', 'interface_name', 'fetch_time']]
            
            logger.info(f"获取龙虎榜数据成功: {len(df)} 条记录, 日期: {trade_date}")
            return df
            
        except Exception as e:
            logger.error(f"获取龙虎榜数据失败: {e}")
            return pd.DataFrame()
    
    async def get_announcements(self, ts_code: str = None, **kwargs) -> pd.DataFrame:
        """
        获取上市公司公告 (anns接口)
        需要2000积分
        
        Args:
            ts_code: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            ann_date: 公告日期
            
        Returns:
            DataFrame: 公告数据
        """
        try:
            if not self.api:
                raise Exception("Tushare API未初始化")
            
            params = {}
            if ts_code:
                params['ts_code'] = ts_code
            
            # 处理其他参数
            for key in ['start_date', 'end_date', 'ann_date']:
                if key in kwargs:
                    params[key] = kwargs[key]
            
            # 限制返回条数避免过多数据
            if 'limit' not in params:
                params['limit'] = 1000
            
            df = self.api.anns(**params)
            
            # 数据处理和标准化
            if not df.empty:
                df['data_source'] = 'Tushare'
                df['interface_name'] = '上市公司公告'
                df['fetch_time'] = datetime.now()
                
                # 重要公告字段
                key_fields = ['ts_code', 'ann_date', 'ann_type', 'title', 'content']
                available_cols = [col for col in key_fields if col in df.columns]
                if available_cols:
                    df = df[available_cols + ['data_source', 'interface_name', 'fetch_time']]
                
                # 截断过长的内容
                if 'content' in df.columns:
                    df['content'] = df['content'].astype(str).str[:500] + '...'
            
            logger.info(f"获取公司公告成功: {len(df)} 条记录, 股票: {ts_code}")
            return df
            
        except Exception as e:
            logger.error(f"获取公司公告失败: {e}")
            return pd.DataFrame()
    
    async def get_trade_calendar(self, **kwargs) -> pd.DataFrame:
        """
        获取交易日历 (trade_cal接口)
        免费接口
        
        Args:
            exchange: 交易所 ('SSE', 'SZSE')
            start_date: 开始日期
            end_date: 结束日期
            is_open: 是否交易日 ('0', '1')
            
        Returns:
            DataFrame: 交易日历数据
        """
        try:
            if not self.api:
                raise Exception("Tushare API未初始化")
            
            params = {'exchange': 'SSE'}  # 默认上交所
            
            # 处理参数
            for key in ['exchange', 'start_date', 'end_date', 'is_open', 'cal_date']:
                if key in kwargs:
                    params[key] = kwargs[key]
            
            df = self.api.trade_cal(**params)
            
            # 数据处理和标准化
            if not df.empty:
                df['data_source'] = 'Tushare'
                df['interface_name'] = 'A股交易日历'
                df['fetch_time'] = datetime.now()
                
                # 重要日历字段
                key_fields = ['exchange', 'cal_date', 'is_open', 'pretrade_date']
                available_cols = [col for col in key_fields if col in df.columns]
                if available_cols:
                    df = df[available_cols + ['data_source', 'interface_name', 'fetch_time']]
            
            logger.info(f"获取交易日历成功: {len(df)} 条记录")
            return df
            
        except Exception as e:
            logger.error(f"获取交易日历失败: {e}")
            return pd.DataFrame()
    
    def get_interface_info(self) -> Dict[str, Dict]:
        """获取接口信息"""
        return {
            'fina_indicator': {
                'name': '关键财务比率',
                'description': 'Tushare专业财务比率指标，包含150个财务指标',
                'points_required': 2000,
                'fields_count': 150,
                'update_frequency': '季度更新',
                'data_quality': 'A级-权威完整'
            },
            'top_list': {
                'name': '龙虎榜上榜数据',
                'description': 'Tushare权威龙虎榜数据，主力资金追踪',
                'points_required': 2000,
                'fields_count': 15,
                'update_frequency': '日更新',
                'data_quality': 'A级-权威数据'
            },
            'anns': {
                'name': '上市公司公告',
                'description': 'Tushare完整上市公司公告数据，基本面跟踪',
                'points_required': 2000,
                'fields_count': 5,
                'update_frequency': '实时更新',
                'data_quality': 'A级-完整公告'
            },
            'trade_cal': {
                'name': 'A股交易日历',
                'description': 'Tushare权威交易日历，交易计划制定基础',
                'points_required': 0,  # 免费
                'fields_count': 4,
                'update_frequency': '年度更新',
                'data_quality': 'A级-权威标准'
            }
        }

# 工厂模式创建适配器
class TushareAdapterFactory:
    """Tushare适配器工厂"""
    
    @staticmethod
    def create_financial_adapter(token: str) -> TushareFinancialAdapter:
        """创建Tushare财务适配器"""
        return TushareFinancialAdapter(token)
    
    @staticmethod
    def get_interface_mapping() -> Dict[str, str]:
        """获取接口映射关系"""
        return {
            '关键财务比率': 'get_financial_indicators',
            '龙虎榜上榜数据': 'get_top_list',
            '上市公司公告': 'get_announcements',
            'A股交易日历': 'get_trade_calendar'
        }
    
    @staticmethod
    def get_points_requirement() -> Dict[str, int]:
        """获取积分要求"""
        return {
            '关键财务比率': 2000,
            '龙虎榜上榜数据': 2000,
            '上市公司公告': 2000,
            'A股交易日历': 0  # 免费
        }