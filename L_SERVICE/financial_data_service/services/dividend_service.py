#!/usr/bin/env python3
"""
分红送股数据服务实现
L3_SERVICE_LAYER - 业务逻辑处理
针对dividend优化的服务实现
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

from L_ADAPTER.data_adapters.tushare_adapter.services.dividend_adapter import DividendTushareAdapter
from L_STORAGE.managers.financial_data_storage import FinancialDataStorage

logger = logging.getLogger(__name__)

class DividendService:
    """分红送股数据服务"""
    
    def __init__(self):
        self.adapter = DividendTushareAdapter()
        self.storage = FinancialDataStorage()
        
    async def get_dividend_data(self, **kwargs) -> Dict[str, Any]:
        """分红送股数据数据获取服务"""
        try:
            # 应用业务逻辑预处理
            processed_params = self._apply_business_rules(**kwargs)
            
            # 从适配器获取数据
            data = await self.adapter.get_dividend_data(**processed_params)
            
            if data.empty:
                return {
                    'success': False,
                    'message': '分红送股数据数据为空',
                    'data': []
                }
            
            # 业务数据处理和验证
            processed_data = await self._process_business_data(data)
            
            # 存储到四层存储架构
            await self._store_data(processed_data)
            
            return {
                'success': True,
                'message': f'获取分红送股数据数据成功',
                'count': len(processed_data),
                'data': processed_data.to_dict('records')
            }
            
        except Exception as e:
            logger.error(f"❌ 分红送股数据服务获取数据失败: {e}")
            return {
                'success': False,
                'message': f'分红送股数据服务异常: {str(e)}',
                'data': []
            }
    
    def _apply_business_rules(self, **kwargs) -> Dict[str, Any]:
        """应用业务规则"""
        
                # 分红业务规则：关注高分红股票
                if 'ts_code' not in kwargs:
                    # 获取近期有分红记录的股票
                    kwargs['ann_date'] = f'{datetime.now().year}0101'
                
        return kwargs
    
    async def _process_business_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """业务数据处理"""
        try:
            # 业务特定的数据处理
            
                # 分红收益率计算
                if 'cash_div' in data.columns and 'close_price' in data.columns:
                    data['dividend_yield'] = (data['cash_div'] / data['close_price'] * 100).round(4)
                # 分红状态标准化
                if 'div_proc' in data.columns:
                    data['div_status'] = data['div_proc'].map({
                        '预案': 'proposed', '实施': 'implemented', '取消': 'cancelled'
                    }).fillna('unknown')
                
            
            # 通用处理
            data = data.dropna(how='all')
            data = self._validate_data(data)
            
            return data
            
        except Exception as e:
            logger.error(f"❌ 分红送股数据业务数据处理失败: {e}")
            raise
    
    def _validate_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """数据验证"""
        if data.empty:
            raise ValueError("分红送股数据数据验证失败：数据为空")
        
        
                # 分红数据验证：金额不应为负
                if 'cash_div' in data.columns:
                    negative_dividend = data[data['cash_div'] < 0]
                    if not negative_dividend.empty:
                        logger.warning(f"发现负分红数据：{len(negative_dividend)}条")
                
        
        return data
    
    async def _store_data(self, data: pd.DataFrame):
        """存储数据到四层存储架构"""
        try:
            await self.storage.store_financial_data(
                table_name='stock_dividend',
                data=data,
                storage_layers=['mysql', 'clickhouse']
            )
            
            logger.info(f"✅ 分红送股数据数据存储成功: {len(data)}条")
            
        except Exception as e:
            logger.error(f"❌ 分红送股数据数据存储失败: {e}")
            raise
    
    async def get_analytics_dividend_data(self, **kwargs) -> Dict[str, Any]:
        """获取分红送股数据分析数据"""
        try:
            
                # 高分红股票统计
                data = await self.storage.get_latest_data(
                    table_name='{interface_info['table_name']}',
                    limit=kwargs.get('limit', 500)
                )
                
                if data:
                    df = pd.DataFrame(data)
                    high_dividend = df[df['cash_div'] > 0.5] if 'cash_div' in df.columns else df
                    return {
                        'success': True,
                        'message': '高分红股票分析完成',
                        'count': len(high_dividend),
                        'data': high_dividend.to_dict('records')[:20]  # 返回前20只
                    }
                else:
                    return {'success': False, 'message': '无分析数据', 'data': []}
                
            
        except Exception as e:
            logger.error(f"❌ 分红送股数据分析数据获取失败: {e}")
            return {
                'success': False,
                'message': f'分红送股数据分析服务异常: {str(e)}',
                'data': []
            }
