#!/usr/bin/env python3
"""
期货主力合约适配器实现
L4_ADAPTER_LAYER - Tushare数据源适配
特针对fut_basic接口优化的适配器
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

class Fut_BasicTushareAdapter:
    """期货主力合约Tushare适配器"""
    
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
            logger.info("✅ 期货主力合约适配器初始化成功")
            
        except Exception as e:
            logger.error(f"❌ 期货主力合约适配器初始化失败: {e}")
            raise
    
    async def get_fut_basic_data(self, **kwargs) -> pd.DataFrame:
        """期货主力合约数据获取"""
        try:
            if not self.pro:
                self._initialize_client()
            
            # 应用接口特定的参数预处理
            processed_kwargs = self._preprocess_params(**kwargs)
            
            # 调用Tushare API
            data = self.pro.fut_basic(**processed_kwargs)
            
            if data is not None and not data.empty:
                logger.info(f"✅ 获取期货主力合约数据成功: {len(data)}条")
                return self._transform_data(data)
            else:
                logger.warning(f"⚠️ 期货主力合约数据为空")
                return pd.DataFrame()
                
        except Exception as e:
            logger.error(f"❌ 获取期货主力合约数据失败: {e}")
            raise
    
    def _preprocess_params(self, **kwargs) -> Dict[str, Any]:
        """接口特定的参数预处理"""
        
                # 期货基础信息可以指定交易所
                if 'exchange' not in kwargs:
                    kwargs['exchange'] = 'SHFE'  # 默认上期所
                
        return kwargs
    
    def _transform_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """数据格式转换"""
        try:
            # 接口特定的数据转换
            
                # 期货代码标准化
                if 'ts_code' in data.columns:
                    data['ts_code'] = data['ts_code'].astype(str)
                if 'symbol' in data.columns:
                    data['symbol'] = data['symbol'].astype(str)
                
            
            # 通用转换
            data['created_at'] = datetime.now()
            data['updated_at'] = datetime.now()
            data = data.dropna(how='all')
            
            return data
            
        except Exception as e:
            logger.error(f"❌ 期货主力合约数据转换失败: {e}")
            raise
    
    def get_default_params(self) -> Dict[str, Any]:
        """获取默认查询参数"""
        
                return {
                    'exchange': 'SHFE'  # 上海期货交易所
                }
