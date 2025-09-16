#!/usr/bin/env python3
"""
股票公告数据服务实现
L3_SERVICE_LAYER - 业务逻辑处理
针对anns优化的服务实现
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

from L_ADAPTER.data_adapters.tushare_adapter.services.anns_adapter import AnnsTushareAdapter
from L_STORAGE.managers.financial_data_storage import FinancialDataStorage

logger = logging.getLogger(__name__)

class AnnsService:
    """股票公告数据服务"""
    
    def __init__(self):
        self.adapter = AnnsTushareAdapter()
        self.storage = FinancialDataStorage()
        
    async def get_anns_data(self, **kwargs) -> Dict[str, Any]:
        """股票公告数据数据获取服务"""
        try:
            # 应用业务逻辑预处理
            processed_params = self._apply_business_rules(**kwargs)
            
            # 从适配器获取数据
            data = await self.adapter.get_anns_data(**processed_params)
            
            if data.empty:
                return {
                    'success': False,
                    'message': '股票公告数据数据为空',
                    'data': []
                }
            
            # 业务数据处理和验证
            processed_data = await self._process_business_data(data)
            
            # 存储到四层存储架构
            await self._store_data(processed_data)
            
            return {
                'success': True,
                'message': f'获取股票公告数据数据成功',
                'count': len(processed_data),
                'data': processed_data.to_dict('records')
            }
            
        except Exception as e:
            logger.error(f"❌ 股票公告数据服务获取数据失败: {e}")
            return {
                'success': False,
                'message': f'股票公告数据服务异常: {str(e)}',
                'data': []
            }
    
    def _apply_business_rules(self, **kwargs) -> Dict[str, Any]:
        """应用业务规则"""
        
                # 公告查询业务规则：避免查询过大范围
                if 'start_date' in kwargs and 'end_date' in kwargs:
                    start = datetime.strptime(kwargs['start_date'], '%Y%m%d')
                    end = datetime.strptime(kwargs['end_date'], '%Y%m%d')
                    if (end - start).days > 90:
                        kwargs['start_date'] = (end - timedelta(days=90)).strftime('%Y%m%d')
                
        return kwargs
    
    async def _process_business_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """业务数据处理"""
        try:
            # 业务特定的数据处理
            
                # 公告内容分类和重要性标记
                if 'ann_type' in data.columns:
                    data['importance'] = data['ann_type'].apply(self._classify_announcement_importance)
                if 'title' in data.columns:
                    data['keyword_tags'] = data['title'].apply(self._extract_keywords)
                
            
            # 通用处理
            data = data.dropna(how='all')
            data = self._validate_data(data)
            
            return data
            
        except Exception as e:
            logger.error(f"❌ 股票公告数据业务数据处理失败: {e}")
            raise
    
    def _validate_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """数据验证"""
        if data.empty:
            raise ValueError("股票公告数据数据验证失败：数据为空")
        
        
                # 公告数据验证
                if 'ts_code' in data.columns and data['ts_code'].isnull().any():
                    logger.warning("发现股票代码为空的公告数据")
                
        
        return data
    
    async def _store_data(self, data: pd.DataFrame):
        """存储数据到四层存储架构"""
        try:
            await self.storage.store_financial_data(
                table_name='stock_announcements',
                data=data,
                storage_layers=['mysql', 'clickhouse']
            )
            
            logger.info(f"✅ 股票公告数据数据存储成功: {len(data)}条")
            
        except Exception as e:
            logger.error(f"❌ 股票公告数据数据存储失败: {e}")
            raise
    
    async def get_analytics_anns_data(self, **kwargs) -> Dict[str, Any]:
        """获取股票公告数据分析数据"""
        try:
            
                # 公告热点分析
                data = await self.storage.get_latest_data(
                    table_name='{interface_info['table_name']}',
                    limit=kwargs.get('limit', 100)
                )
                
                # 统计不同类型公告数量
                if data:
                    df = pd.DataFrame(data)
                    analysis = df['ann_type'].value_counts().to_dict()
                    return {
                        'success': True,
                        'message': '公告热点分析完成',
                        'data': analysis
                    }
                else:
                    return {'success': False, 'message': '无分析数据', 'data': {}}
                
            
        except Exception as e:
            logger.error(f"❌ 股票公告数据分析数据获取失败: {e}")
            return {
                'success': False,
                'message': f'股票公告数据分析服务异常: {str(e)}',
                'data': []
            }
