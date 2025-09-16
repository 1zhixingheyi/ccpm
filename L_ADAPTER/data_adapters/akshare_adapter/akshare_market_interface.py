#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AKShare市场数据适配器
L_ADAPTER层 - AKShare市场数据接口适配实现

Author: 量化交易系统开发团队
Date: 2025-09-02
Version: 1.0  
Purpose: 适配AKShare的P2级市场数据接口
"""

import logging
import pandas as pd
import akshare as ak
from typing import Dict, List, Optional, Any
from datetime import datetime
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)

class AKShareMarketInterface(ABC):
    """AKShare市场数据接口抽象基类"""
    
    @abstractmethod
    async def get_individual_fund_flow(self, stock_code: str, market: str = 'sz') -> pd.DataFrame:
        """获取个股资金流向数据"""
        pass
    
    @abstractmethod
    async def get_market_fund_flow_rank(self, indicator: str = '今日') -> pd.DataFrame:
        """获取全市场资金流向排名"""
        pass
    
    @abstractmethod
    async def get_commodity_spot_price(self) -> pd.DataFrame:
        """获取商品现货价格数据"""
        pass
    
    @abstractmethod
    async def get_industry_board_data(self) -> pd.DataFrame:
        """获取申万行业分类数据"""
        pass
    
    @abstractmethod
    async def get_concept_board_data(self) -> pd.DataFrame:
        """获取概念板块数据"""
        pass

class AKShareMarketAdapter(AKShareMarketInterface):
    """AKShare市场数据适配器实现"""
    
    def __init__(self, timeout: int = 30):
        """初始化AKShare适配器"""
        self.timeout = timeout
        self.session_info = {
            'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'timeout': timeout
        }
        logger.info("AKShare市场数据适配器初始化成功")
    
    async def get_individual_fund_flow(self, stock_code: str, market: str = 'sz') -> pd.DataFrame:
        """
        获取个股资金流向数据 (stock_individual_fund_flow接口)
        免费接口，量价分析核心指标
        
        Args:
            stock_code: 股票代码 (如 '000001')
            market: 市场代码 ('sz'=深市, 'sh'=沪市)
            
        Returns:
            DataFrame: 个股资金流向数据
        """
        try:
            # 调用AKShare接口
            df = ak.stock_individual_fund_flow(stock=stock_code, market=market)
            
            # 数据处理和标准化
            if not df.empty:
                df['data_source'] = 'AKShare'
                df['interface_name'] = '个股资金净流入'
                df['fetch_time'] = datetime.now()
                df['stock_code_input'] = f"{stock_code}.{'SZ' if market == 'sz' else 'SH'}"
                
                # 标准化列名
                column_mapping = {
                    '股票代码': 'stock_code',
                    '股票名称': 'stock_name', 
                    '最新价': 'close_price',
                    '今日涨跌幅': 'pct_change',
                    '今日主力净流入-净额': 'main_net_inflow',
                    '今日主力净流入-净占比': 'main_net_inflow_ratio',
                    '今日超大单净流入-净额': 'huge_net_inflow',
                    '今日超大单净流入-净占比': 'huge_net_inflow_ratio',
                    '今日大单净流入-净额': 'big_net_inflow',
                    '今日大单净流入-净占比': 'big_net_inflow_ratio',
                    '今日中单净流入-净额': 'medium_net_inflow',
                    '今日中单净流入-净占比': 'medium_net_inflow_ratio',
                    '今日小单净流入-净额': 'small_net_inflow',
                    '今日小单净流入-净占比': 'small_net_inflow_ratio'
                }
                
                # 重命名存在的列
                available_mapping = {old: new for old, new in column_mapping.items() if old in df.columns}
                df = df.rename(columns=available_mapping)
            
            logger.info(f"获取个股资金流向成功: {stock_code}.{market.upper()}, {len(df)} 条记录")
            return df
            
        except Exception as e:
            logger.error(f"获取个股资金流向失败: {e}")
            return pd.DataFrame()
    
    async def get_market_fund_flow_rank(self, indicator: str = '今日') -> pd.DataFrame:
        """
        获取全市场资金流向排名 (stock_individual_fund_flow_rank接口)  
        免费接口，市场情绪分析指标
        
        Args:
            indicator: 时间周期 ('今日', '3日', '5日', '10日')
            
        Returns:
            DataFrame: 全市场资金流向排名
        """
        try:
            # 调用AKShare接口
            df = ak.stock_individual_fund_flow_rank(indicator=indicator)
            
            # 数据处理和标准化
            if not df.empty:
                df['data_source'] = 'AKShare'
                df['interface_name'] = '全市场资金流向'
                df['fetch_time'] = datetime.now()
                df['indicator_period'] = indicator
                
                # 标准化列名
                column_mapping = {
                    '序号': 'rank_no',
                    '代码': 'stock_code',
                    '名称': 'stock_name',
                    '最新价': 'close_price',
                    '涨跌幅': 'pct_change',
                    '主力净流入-净额': 'main_net_inflow',
                    '主力净流入-净占比': 'main_net_inflow_ratio',
                    '超大单净流入-净额': 'huge_net_inflow',
                    '超大单净流入-净占比': 'huge_net_inflow_ratio',
                    '大单净流入-净额': 'big_net_inflow',
                    '大单净流入-净占比': 'big_net_inflow_ratio',
                    '中单净流入-净额': 'medium_net_inflow',
                    '中单净流入-净占比': 'medium_net_inflow_ratio',
                    '小单净流入-净额': 'small_net_inflow',
                    '小单净流入-净占比': 'small_net_inflow_ratio'
                }
                
                available_mapping = {old: new for old, new in column_mapping.items() if old in df.columns}
                df = df.rename(columns=available_mapping)
                
                # 限制返回条数
                df = df.head(500)  # 取前500名
            
            logger.info(f"获取市场资金流向排名成功: {indicator}周期, {len(df)} 条记录")
            return df
            
        except Exception as e:
            logger.error(f"获取市场资金流向排名失败: {e}")
            return pd.DataFrame()
    
    async def get_commodity_spot_price(self) -> pd.DataFrame:
        """
        获取商品现货价格数据 (futures_spot_price接口)
        免费接口，大宗商品影响分析
        
        Returns:
            DataFrame: 商品期现价格对比数据
        """
        try:
            # 调用AKShare接口
            df = ak.futures_spot_price()
            
            # 数据处理和标准化
            if not df.empty:
                df['data_source'] = 'AKShare'
                df['interface_name'] = '商品现货价格'
                df['fetch_time'] = datetime.now()
                
                # 标准化列名
                column_mapping = {
                    '品种': 'commodity_name',
                    '现货价格': 'spot_price',
                    '主力合约': 'main_contract',
                    '期货价格': 'futures_price',
                    '期现价差': 'basis_spread',
                    '期现基差率': 'basis_ratio'
                }
                
                available_mapping = {old: new for old, new in column_mapping.items() if old in df.columns}
                df = df.rename(columns=available_mapping)
                
                # 数据类型转换
                numeric_cols = ['spot_price', 'futures_price', 'basis_spread', 'basis_ratio']
                for col in numeric_cols:
                    if col in df.columns:
                        df[col] = pd.to_numeric(df[col], errors='coerce')
            
            logger.info(f"获取商品现货价格成功: {len(df)} 个品种")
            return df
            
        except Exception as e:
            logger.error(f"获取商品现货价格失败: {e}")
            return pd.DataFrame()
    
    async def get_industry_board_data(self) -> pd.DataFrame:
        """
        获取申万行业分类数据 (stock_board_industry_name_em接口)
        免费接口，板块轮动分析
        
        Returns:
            DataFrame: 行业板块实时数据
        """
        try:
            # 调用AKShare接口
            df = ak.stock_board_industry_name_em()
            
            # 数据处理和标准化
            if not df.empty:
                df['data_source'] = 'AKShare'
                df['interface_name'] = '申万行业分类'
                df['fetch_time'] = datetime.now()
                
                # 标准化列名
                column_mapping = {
                    '排名': 'rank_no',
                    '板块名称': 'industry_name',
                    '板块代码': 'industry_code',
                    '最新价': 'close_price',
                    '涨跌额': 'price_change',
                    '涨跌幅': 'pct_change',
                    '总市值': 'total_market_value',
                    '换手率': 'turnover_rate',
                    '上涨家数': 'rise_count',
                    '下跌家数': 'fall_count',
                    '领涨股票': 'leading_stock',
                    '领涨股票涨跌幅': 'leading_stock_pct_change'
                }
                
                available_mapping = {old: new for old, new in column_mapping.items() if old in df.columns}
                df = df.rename(columns=available_mapping)
                
                # 数据类型转换
                numeric_cols = ['close_price', 'price_change', 'pct_change', 'total_market_value', 'turnover_rate']
                for col in numeric_cols:
                    if col in df.columns:
                        df[col] = pd.to_numeric(df[col], errors='coerce')
            
            logger.info(f"获取申万行业分类成功: {len(df)} 个行业")
            return df
            
        except Exception as e:
            logger.error(f"获取申万行业分类失败: {e}")
            return pd.DataFrame()
    
    async def get_concept_board_data(self) -> pd.DataFrame:
        """
        获取概念板块数据 (stock_board_concept_name_em接口)
        免费接口，热点跟踪分析
        
        Returns:
            DataFrame: 概念板块实时数据
        """
        try:
            # 调用AKShare接口
            df = ak.stock_board_concept_name_em()
            
            # 数据处理和标准化
            if not df.empty:
                df['data_source'] = 'AKShare'
                df['interface_name'] = '概念板块轮动'
                df['fetch_time'] = datetime.now()
                
                # 标准化列名
                column_mapping = {
                    '排名': 'rank_no',
                    '板块名称': 'concept_name', 
                    '板块代码': 'concept_code',
                    '最新价': 'close_price',
                    '涨跌额': 'price_change',
                    '涨跌幅': 'pct_change',
                    '总市值': 'total_market_value',
                    '换手率': 'turnover_rate',
                    '上涨家数': 'rise_count',
                    '下跌家数': 'fall_count',
                    '领涨股票': 'leading_stock',
                    '领涨股票-涨跌幅': 'leading_stock_pct_change'
                }
                
                available_mapping = {old: new for old, new in column_mapping.items() if old in df.columns}
                df = df.rename(columns=available_mapping)
                
                # 数据类型转换
                numeric_cols = ['close_price', 'price_change', 'pct_change', 'total_market_value', 'turnover_rate']
                for col in numeric_cols:
                    if col in df.columns:
                        df[col] = pd.to_numeric(df[col], errors='coerce')
            
            logger.info(f"获取概念板块数据成功: {len(df)} 个概念")
            return df
            
        except Exception as e:
            logger.error(f"获取概念板块数据失败: {e}")
            return pd.DataFrame()
    
    async def get_limit_up_pool(self, date: str = None) -> pd.DataFrame:
        """
        获取涨停板股票池 (stock_zt_pool_em接口)
        免费接口，热点挖掘分析
        
        Args:
            date: 查询日期 (如 '20240801')，默认为最近交易日
            
        Returns:
            DataFrame: 涨停板股票数据
        """
        try:
            # 调用AKShare接口
            if date:
                df = ak.stock_zt_pool_em(date=date)
            else:
                df = ak.stock_zt_pool_em()
            
            # 数据处理和标准化
            if not df.empty:
                df['data_source'] = 'AKShare'
                df['interface_name'] = '涨停板股票池'
                df['fetch_time'] = datetime.now()
                df['query_date'] = date or datetime.now().strftime('%Y%m%d')
                
                # 标准化列名  
                column_mapping = {
                    '序号': 'rank_no',
                    '代码': 'stock_code',
                    '名称': 'stock_name',
                    '最新价': 'close_price',
                    '涨跌幅': 'pct_change',
                    '成交额': 'amount',
                    '流通市值': 'float_market_value',
                    '总市值': 'total_market_value',
                    '换手率': 'turnover_rate',
                    '封板资金': 'limit_up_amount',
                    '首次封板时间': 'first_limit_time',
                    '最后封板时间': 'last_limit_time',
                    '封板次数': 'limit_times',
                    '开板次数': 'open_times',
                    '连板天数': 'continuous_days',
                    '所属行业': 'industry'
                }
                
                available_mapping = {old: new for old, new in column_mapping.items() if old in df.columns}
                df = df.rename(columns=available_mapping)
            
            logger.info(f"获取涨停板股票池成功: {date or '最近交易日'}, {len(df)} 只股票")
            return df
            
        except Exception as e:
            logger.error(f"获取涨停板股票池失败: {e}")
            return pd.DataFrame()
    
    def get_interface_info(self) -> Dict[str, Dict]:
        """获取接口信息"""
        return {
            'stock_individual_fund_flow': {
                'name': '个股资金净流入',
                'description': 'AKShare个股资金流向分析，量价分析核心指标',
                'points_required': 0,  # 免费
                'fields_count': 13,
                'update_frequency': '日更新',
                'data_quality': 'A级-准确免费'
            },
            'stock_individual_fund_flow_rank': {
                'name': '全市场资金流向',
                'description': 'AKShare全市场资金流向排名，市场情绪分析',
                'points_required': 0,  # 免费
                'fields_count': 13,
                'update_frequency': '实时更新',
                'data_quality': 'A级-AKShare独有'
            },
            'futures_spot_price': {
                'name': '商品现货价格',
                'description': 'AKShare商品期现价格对比，大宗商品影响分析',
                'points_required': 0,  # 免费
                'fields_count': 6,
                'update_frequency': '实时更新',
                'data_quality': 'A级-AKShare独有'
            },
            'stock_board_industry_name_em': {
                'name': '申万行业分类',
                'description': 'AKShare行业板块实时数据，板块轮动分析',
                'points_required': 0,  # 免费
                'fields_count': 11,
                'update_frequency': '实时更新',
                'data_quality': 'A级-实时行业数据'
            },
            'stock_board_concept_name_em': {
                'name': '概念板块轮动',
                'description': 'AKShare概念板块实时数据，热点跟踪分析',
                'points_required': 0,  # 免费
                'fields_count': 11,
                'update_frequency': '实时更新',
                'data_quality': 'A级-热点概念跟踪'
            }
        }

# 工厂模式创建适配器
class AKShareAdapterFactory:
    """AKShare适配器工厂"""
    
    @staticmethod
    def create_market_adapter(timeout: int = 30) -> AKShareMarketAdapter:
        """创建AKShare市场数据适配器"""
        return AKShareMarketAdapter(timeout)
    
    @staticmethod
    def get_interface_mapping() -> Dict[str, str]:
        """获取接口映射关系"""
        return {
            '个股资金净流入': 'get_individual_fund_flow',
            '全市场资金流向': 'get_market_fund_flow_rank',
            '商品现货价格': 'get_commodity_spot_price',
            '申万行业分类': 'get_stock_board_industry',
            '概念板块轮动': 'get_stock_board_concept',
            '涨停板股票池': 'get_limit_up_pool'
        }
    
    @staticmethod
    def get_free_interfaces() -> List[str]:
        """获取免费接口列表"""
        return [
            '个股资金净流入',
            '全市场资金流向', 
            '商品现货价格',
            '申万行业分类',
            '概念板块轮动',
            '涨停板股票池'
        ]