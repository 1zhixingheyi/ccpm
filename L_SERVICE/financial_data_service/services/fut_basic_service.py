#!/usr/bin/env python3
"""
期货主力合约服务实现
L3_SERVICE_LAYER - 业务逻辑处理
针对fut_basic优化的服务实现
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

from L_ADAPTER.data_adapters.tushare_adapter.services.fut_basic_adapter import Fut_BasicTushareAdapter
from L_STORAGE.managers.financial_data_storage import FinancialDataStorage

logger = logging.getLogger(__name__)

class Fut_BasicService:
    """期货主力合约服务"""
    
    def __init__(self):
        self.adapter = Fut_BasicTushareAdapter()
        self.storage = FinancialDataStorage()
        
    async def get_fut_basic_data(self, **kwargs) -> Dict[str, Any]:
        """期货主力合约数据获取服务"""
        try:
            # 应用业务逻辑预处理
            processed_params = self._apply_business_rules(**kwargs)
            
            # 从适配器获取数据
            data = await self.adapter.get_fut_basic_data(**processed_params)
            
            if data.empty:
                return {
                    'success': False,
                    'message': '期货主力合约数据为空',
                    'data': []
                }
            
            # 业务数据处理和验证
            processed_data = await self._process_business_data(data)
            
            # 存储到四层存储架构
            await self._store_data(processed_data)
            
            return {
                'success': True,
                'message': f'获取期货主力合约数据成功',
                'count': len(processed_data),
                'data': processed_data.to_dict('records')
            }
            
        except Exception as e:
            logger.error(f"❌ 期货主力合约服务获取数据失败: {e}")
            return {
                'success': False,
                'message': f'期货主力合约服务异常: {str(e)}',
                'data': []
            }
    
    def _apply_business_rules(self, **kwargs) -> Dict[str, Any]:
        """应用业务规则"""
        
                # 期货合约业务规则：关注主力合约
                if 'exchange' not in kwargs:
                    kwargs['exchange'] = 'SHFE'  # 默认上期所主力品种
                
        return kwargs
    
    async def _process_business_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """业务数据处理"""
        try:
            # 业务特定的数据处理
            
                # 期货合约活跃度评估
                if 'list_date' in data.columns and 'delist_date' in data.columns:
                    today = datetime.now().strftime('%Y%m%d')
                    data['is_active'] = (data['list_date'] <= today) & (data['delist_date'] >= today)
                # 合约月份提取
                if 'symbol' in data.columns:
                    data['contract_month'] = data['symbol'].str[-4:]
                
            
            # 通用处理
            data = data.dropna(how='all')
            data = self._validate_data(data)
            
            return data
            
        except Exception as e:
            logger.error(f"❌ 期货主力合约业务数据处理失败: {e}")
            raise
    
    def _validate_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """数据验证"""
        if data.empty:
            raise ValueError("期货主力合约数据验证失败：数据为空")
        
        
                # 期货合约验证：检查必要字段
                required_fields = ['ts_code', 'symbol', 'exchange']
                for field in required_fields:
                    if field in data.columns and data[field].isnull().any():
                        logger.warning(f"期货合约{field}字段存在空值")
                
        
        return data
    
    async def _store_data(self, data: pd.DataFrame):
        """存储数据到四层存储架构"""
        try:
            await self.storage.store_financial_data(
                table_name='futures_basic',
                data=data,
                storage_layers=['mysql', 'clickhouse']
            )
            
            logger.info(f"✅ 期货主力合约数据存储成功: {len(data)}条")
            
        except Exception as e:
            logger.error(f"❌ 期货主力合约数据存储失败: {e}")
            raise
    
    async def get_analytics_fut_basic_data(self, **kwargs) -> Dict[str, Any]:
        """获取期货主力合约分析数据"""
        try:
            
                # 期货品种活跃度分析
                data = await self.storage.get_latest_data(
                    table_name='{interface_info['table_name']}',
                    limit=kwargs.get('limit', 200)
                )
                
                if data:
                    df = pd.DataFrame(data)
                    exchange_stats = df['exchange'].value_counts().to_dict()
                    return {
                        'success': True,
                        'message': '期货品种分析完成',
                        'data': {'exchange_distribution': exchange_stats}
                    }
                else:
                    return {'success': False, 'message': '无分析数据', 'data': {}}
                
            
        except Exception as e:
            logger.error(f"❌ 期货主力合约分析数据获取失败: {e}")
            return {
                'success': False,
                'message': f'期货主力合约分析服务异常: {str(e)}',
                'data': []
            }
