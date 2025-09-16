#!/usr/bin/env python3
"""
股东增减持服务实现
L3_SERVICE_LAYER - 业务逻辑处理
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

from L_ADAPTER.data_adapters.tushare_adapter.services.stk_holdertrade_adapter import Stk_HoldertradeTushareAdapter
from L_STORAGE.managers.financial_data_storage import FinancialDataStorage

logger = logging.getLogger(__name__)

class Stk_HoldertradeService:
    """股东增减持服务"""
    
    def __init__(self):
        self.adapter = Stk_HoldertradeTushareAdapter()
        self.storage = FinancialDataStorage()
        
    async def get_stk_holdertrade_data(self, 
                                     start_date: Optional[str] = None,
                                     end_date: Optional[str] = None,
                                     ts_code: Optional[str] = None,
                                     **kwargs) -> Dict[str, Any]:
        """股东增减持数据获取服务"""
        try:
            # 构建查询参数
            params = self._build_query_params(start_date, end_date, ts_code, **kwargs)
            
            # 从适配器获取数据
            data = await self.adapter.get_stk_holdertrade_data(**params)
            
            if data.empty:
                return {
                    'success': False,
                    'message': '股东增减持数据为空',
                    'data': []
                }
            
            # 数据处理和验证
            processed_data = self._process_data(data)
            
            # 存储到四层存储架构
            await self._store_data(processed_data)
            
            return {
                'success': True,
                'message': f'获取股东增减持数据成功',
                'count': len(processed_data),
                'data': processed_data.to_dict('records')
            }
            
        except Exception as e:
            logger.error(f"❌ 股东增减持服务获取数据失败: {e}")
            return {
                'success': False,
                'message': f'股东增减持服务异常: {str(e)}',
                'data': []
            }
    
    def _build_query_params(self, start_date: str, end_date: str, ts_code: str, **kwargs) -> Dict:
        """构建查询参数"""
        params = {}
        
        if start_date:
            params['start_date'] = start_date
        if end_date:
            params['end_date'] = end_date
        if ts_code:
            params['ts_code'] = ts_code
            
        # 如果没有指定日期，默认获取最近7天数据
        if not start_date and not end_date:
            params['trade_date'] = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
        
        params.update(kwargs)
        return params
    
    def _process_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """股东增减持数据处理"""
        try:
            # 数据质量检查
            data = data.dropna(how='all')
            
            # 数据类型转换
            data = self._convert_data_types(data)
            
            # 数据验证
            data = self._validate_data(data)
            
            return data
            
        except Exception as e:
            logger.error(f"❌ 股东增减持数据处理失败: {e}")
            raise
    
    def _convert_data_types(self, data: pd.DataFrame) -> pd.DataFrame:
        """数据类型转换"""
        # 根据具体接口进行数据类型转换
        return data
    
    def _validate_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """数据验证"""
        # 数据完整性验证
        if data.empty:
            raise ValueError("股东增减持数据验证失败：数据为空")
        
        return data
    
    async def _store_data(self, data: pd.DataFrame):
        """存储数据到四层存储架构"""
        try:
            # 存储到MySQL和ClickHouse
            await self.storage.store_financial_data(
                table_name='stock_holder_trade',
                data=data,
                storage_layers=['mysql', 'clickhouse']
            )
            
            logger.info(f"✅ 股东增减持数据存储成功: {len(data)}条")
            
        except Exception as e:
            logger.error(f"❌ 股东增减持数据存储失败: {e}")
            raise
    
    async def get_latest_stk_holdertrade_data(self, limit: int = 100) -> Dict[str, Any]:
        """获取最新股东增减持数据"""
        try:
            # 从存储层获取最新数据
            data = await self.storage.get_latest_data(
                table_name='stock_holder_trade',
                limit=limit
            )
            
            return {
                'success': True,
                'message': f'获取最新股东增减持数据成功',
                'count': len(data),
                'data': data
            }
            
        except Exception as e:
            logger.error(f"❌ 获取最新股东增减持数据失败: {e}")
            return {
                'success': False,
                'message': f'获取最新股东增减持数据失败: {str(e)}',
                'data': []
            }
