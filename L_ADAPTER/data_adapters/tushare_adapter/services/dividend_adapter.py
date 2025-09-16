#!/usr/bin/env python3
"""
分红送股数据适配器实现
L4_ADAPTER_LAYER - Tushare数据源适配
特针对dividend接口优化的适配器
"""

import tushare as ts
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import logging
from pathlib import Path
import sys

# 添加项目根目录
project_root = Path(__file__).parent.parent.parent.parent
sys.path.append(str(project_root))

from config.configuration_manager import get_service_config

logger = logging.getLogger(__name__)

class DividendTushareAdapter:
    """分红送股数据Tushare适配器"""
    
    def __init__(self):
        self.pro = None
        self._initialize_client()
    
    def _initialize_client(self):
        """初始化Tushare客户端"""
        try:
            config = get_service_config("market_data")
            token = config.get('tushare_token')
            
            if not token:
                raise ValueError("Tushare token未配置")
            
            ts.set_token(token)
            self.pro = ts.pro_api()
            logger.info("✅ 分红送股数据适配器初始化成功")
            
        except Exception as e:
            logger.error(f"❌ 分红送股数据适配器初始化失败: {e}")
            raise
    
    async def get_dividend_data(self, **kwargs) -> pd.DataFrame:
        """分红送股数据数据获取"""
        try:
            if not self.pro:
                self._initialize_client()
            
            # 应用接口特定的参数预处理
            processed_kwargs = self._preprocess_params(**kwargs)
            
            # 调用Tushare API
            data = self.pro.dividend(**processed_kwargs)
            
            if data is not None and not data.empty:
                logger.info(f"✅ 获取分红送股数据数据成功: {len(data)}条")
                return self._transform_data(data)
            else:
                logger.warning(f"⚠️ 分红送股数据数据为空")
                return pd.DataFrame()
                
        except Exception as e:
            logger.error(f"❌ 获取分红送股数据数据失败: {e}")
            raise
    
    def _preprocess_params(self, **kwargs) -> Dict[str, Any]:
        """接口特定的参数预处理"""
        
                # 分红数据通常按年查询
                if 'ann_date' not in kwargs:
                    current_year = datetime.now().year
                    kwargs['ann_date'] = f'{current_year}0101'
                
        return kwargs
    
    def _transform_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """数据格式转换"""
        try:
            # 接口特定的数据转换
            
                # 分红金额数据类型转换
                money_columns = ['cash_div', 'cash_div_tax', 'stk_div', 'stk_bo_rate', 'stk_co_rate']
                for col in money_columns:
                    if col in data.columns:
                        data[col] = pd.to_numeric(data[col], errors='coerce')
                
            
            # 通用转换
            data['created_at'] = datetime.now()
            data['updated_at'] = datetime.now()
            data = data.dropna(how='all')
            
            return data
            
        except Exception as e:
            logger.error(f"❌ 分红送股数据数据转换失败: {e}")
            raise
    
    def get_default_params(self) -> Dict[str, Any]:
        """获取默认查询参数"""
        
                return {
                    'ann_date': f'{datetime.now().year}0101'
                }
