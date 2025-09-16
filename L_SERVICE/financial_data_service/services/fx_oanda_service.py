#!/usr/bin/env python3
"""
外汇汇率服务实现
L3_SERVICE_LAYER - 业务逻辑处理
针对fx_oanda优化的服务实现
"""

import asyncio
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import logging
from pathlib import Path
import sys

# 添加项目根目录
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

from L_ADAPTER.data_adapters.tushare_adapter.services.fx_oanda_adapter import Fx_OandaTushareAdapter
from L_STORAGE.managers.financial_data_storage import FinancialDataStorage

logger = logging.getLogger(__name__)

class Fx_OandaService:
    """外汇汇率服务"""
    
    def __init__(self):
        self.adapter = Fx_OandaTushareAdapter()
        self.storage = FinancialDataStorage()
        
    async def get_fx_oanda_data(self, **kwargs) -> Dict[str, Any]:
        """外汇汇率数据获取服务"""
        try:
            # 应用业务逻辑预处理
            processed_params = self._apply_business_rules(**kwargs)
            
            # 从适配器获取数据
            data = await self.adapter.get_fx_oanda_data(**processed_params)
            
            if data.empty:
                return {
                    'success': False,
                    'message': '外汇汇率数据为空',
                    'data': []
                }
            
            # 业务数据处理和验证
            processed_data = await self._process_business_data(data)
            
            # 存储到四层存储架构
            await self._store_data(processed_data)
            
            return {
                'success': True,
                'message': f'获取外汇汇率数据成功',
                'count': len(processed_data),
                'data': processed_data.to_dict('records')
            }
            
        except Exception as e:
            logger.error(f"❌ 外汇汇率服务获取数据失败: {e}")
            return {
                'success': False,
                'message': f'外汇汇率服务异常: {str(e)}',
                'data': []
            }
    
    def _apply_business_rules(self, **kwargs) -> Dict[str, Any]:
        """应用业务规则"""
        
                # 外汇业务规则：关注主要货币对
                if 'start_date' not in kwargs:
                    kwargs['start_date'] = (datetime.now() - timedelta(days=30)).strftime('%Y%m%d')
                
        return kwargs
    
    async def _process_business_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """业务数据处理"""
        try:
            # 业务特定的数据处理
            
                # 汇率波动计算
                if 'open_rate' in data.columns and 'close_rate' in data.columns:
                    data['daily_change'] = ((data['close_rate'] - data['open_rate']) / data['open_rate'] * 100).round(4)
                if 'high_rate' in data.columns and 'low_rate' in data.columns:
                    data['daily_range'] = ((data['high_rate'] - data['low_rate']) / data['low_rate'] * 100).round(4)
                
            
            # 通用处理
            data = data.dropna(how='all')
            data = self._validate_data(data)
            
            return data
            
        except Exception as e:
            logger.error(f"❌ 外汇汇率业务数据处理失败: {e}")
            raise
    
    def _validate_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """数据验证"""
        if data.empty:
            raise ValueError("外汇汇率数据验证失败：数据为空")
        
        
                # 汇率数据验证：汇率应为正数
                rate_columns = ['open_rate', 'high_rate', 'low_rate', 'close_rate']
                for col in rate_columns:
                    if col in data.columns:
                        negative_rates = data[data[col] <= 0]
                        if not negative_rates.empty:
                            logger.warning(f"发现异常汇率数据：{col}")
                
        
        return data
    
    async def _store_data(self, data: pd.DataFrame):
        """存储数据到四层存储架构"""
        try:
            await self.storage.store_financial_data(
                table_name='forex_rates',
                data=data,
                storage_layers=['mysql', 'clickhouse']
            )
            
            logger.info(f"✅ 外汇汇率数据存储成功: {len(data)}条")
            
        except Exception as e:
            logger.error(f"❌ 外汇汇率数据存储失败: {e}")
            raise
    
    async def get_analytics_fx_oanda_data(self, **kwargs) -> Dict[str, Any]:
        """获取外汇汇率分析数据"""
        try:
            
                # 汇率波动分析
                data = await self.storage.get_latest_data(
                    table_name='{interface_info['table_name']}',
                    limit=kwargs.get('limit', 100)
                )
                
                if data:
                    df = pd.DataFrame(data)
                    if 'daily_change' in df.columns:
                        volatility_stats = {
                            'avg_daily_change': df['daily_change'].mean(),
                            'volatility': df['daily_change'].std(),
                            'max_change': df['daily_change'].max(),
                            'min_change': df['daily_change'].min()
                        }
                        return {
                            'success': True,
                            'message': '汇率波动分析完成',
                            'data': volatility_stats
                        }
                
                return {'success': False, 'message': '无足够数据进行分析', 'data': {}}
                
            
        except Exception as e:
            logger.error(f"❌ 外汇汇率分析数据获取失败: {e}")
            return {
                'success': False,
                'message': f'外汇汇率分析服务异常: {str(e)}',
                'data': []
            }
