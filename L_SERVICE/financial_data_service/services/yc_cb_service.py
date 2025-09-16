#!/usr/bin/env python3
"""
债券收益率服务实现
L3_SERVICE_LAYER - 业务逻辑处理
针对yc_cb优化的服务实现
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

from L_ADAPTER.data_adapters.tushare_adapter.services.yc_cb_adapter import Yc_CbTushareAdapter
from L_STORAGE.managers.financial_data_storage import FinancialDataStorage

logger = logging.getLogger(__name__)

class Yc_CbService:
    """债券收益率服务"""
    
    def __init__(self):
        self.adapter = Yc_CbTushareAdapter()
        self.storage = FinancialDataStorage()
        
    async def get_yc_cb_data(self, **kwargs) -> Dict[str, Any]:
        """债券收益率数据获取服务"""
        try:
            # 应用业务逻辑预处理
            processed_params = self._apply_business_rules(**kwargs)
            
            # 从适配器获取数据
            data = await self.adapter.get_yc_cb_data(**processed_params)
            
            if data.empty:
                return {
                    'success': False,
                    'message': '债券收益率数据为空',
                    'data': []
                }
            
            # 业务数据处理和验证
            processed_data = await self._process_business_data(data)
            
            # 存储到四层存储架构
            await self._store_data(processed_data)
            
            return {
                'success': True,
                'message': f'获取债券收益率数据成功',
                'count': len(processed_data),
                'data': processed_data.to_dict('records')
            }
            
        except Exception as e:
            logger.error(f"❌ 债券收益率服务获取数据失败: {e}")
            return {
                'success': False,
                'message': f'债券收益率服务异常: {str(e)}',
                'data': []
            }
    
    def _apply_business_rules(self, **kwargs) -> Dict[str, Any]:
        """应用业务规则"""
        
                # 债券收益率业务规则：关注期限结构
                if 'trade_date' not in kwargs:
                    kwargs['trade_date'] = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
                
        return kwargs
    
    async def _process_business_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """业务数据处理"""
        try:
            # 业务特定的数据处理
            
                # 收益率曲线分析
                yield_columns = [col for col in data.columns if 'yield' in col.lower()]
                if yield_columns:
                    data['yield_avg'] = data[yield_columns].mean(axis=1)
                    data['yield_spread'] = data[yield_columns].max(axis=1) - data[yield_columns].min(axis=1)
                
            
            # 通用处理
            data = data.dropna(how='all')
            data = self._validate_data(data)
            
            return data
            
        except Exception as e:
            logger.error(f"❌ 债券收益率业务数据处理失败: {e}")
            raise
    
    def _validate_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """数据验证"""
        if data.empty:
            raise ValueError("债券收益率数据验证失败：数据为空")
        
        
                # 收益率数据验证：合理性检查
                yield_columns = [col for col in data.columns if 'yield' in col.lower()]
                for col in yield_columns:
                    if col in data.columns:
                        abnormal = data[(data[col] < -10) | (data[col] > 50)]
                        if not abnormal.empty:
                            logger.warning(f"发现异常收益率数据：{col}")
                
        
        return data
    
    async def _store_data(self, data: pd.DataFrame):
        """存储数据到四层存储架构"""
        try:
            await self.storage.store_financial_data(
                table_name='bonds_yield',
                data=data,
                storage_layers=['mysql', 'clickhouse']
            )
            
            logger.info(f"✅ 债券收益率数据存储成功: {len(data)}条")
            
        except Exception as e:
            logger.error(f"❌ 债券收益率数据存储失败: {e}")
            raise
    
    async def get_analytics_yc_cb_data(self, **kwargs) -> Dict[str, Any]:
        """获取债券收益率分析数据"""
        try:
            
                # 收益率曲线分析
                data = await self.storage.get_latest_data(
                    table_name='{interface_info['table_name']}',
                    limit=kwargs.get('limit', 50)
                )
                
                if data:
                    df = pd.DataFrame(data)
                    # 计算各期限平均收益率
                    yield_cols = [col for col in df.columns if 'yield' in col.lower()]
                    avg_yields = {}
                    for col in yield_cols:
                        if col in df.columns:
                            avg_yields[col] = df[col].mean()
                    
                    return {
                        'success': True,
                        'message': '收益率曲线分析完成',
                        'data': avg_yields
                    }
                else:
                    return {'success': False, 'message': '无分析数据', 'data': {}}
                
            
        except Exception as e:
            logger.error(f"❌ 债券收益率分析数据获取失败: {e}")
            return {
                'success': False,
                'message': f'债券收益率分析服务异常: {str(e)}',
                'data': []
            }
