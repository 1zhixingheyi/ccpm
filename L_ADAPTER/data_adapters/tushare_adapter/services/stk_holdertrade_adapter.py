#!/usr/bin/env python3
"""
股东增减持适配器实现
L4_ADAPTER_LAYER - Tushare数据源适配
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

class Stk_HoldertradeTushareAdapter:
    """股东增减持Tushare适配器"""
    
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
            logger.info("✅ 股东增减持适配器初始化成功")
            
        except Exception as e:
            logger.error(f"❌ 股东增减持适配器初始化失败: {e}")
            raise
    
    async def get_stk_holdertrade_data(self, **kwargs) -> pd.DataFrame:
        """股东增减持数据获取"""
        try:
            if not self.pro:
                self._initialize_client()
            
            # 调用Tushare API
            data = self.pro.stk_holdertrade(**kwargs)
            
            if data is not None and not data.empty:
                logger.info(f"✅ 获取股东增减持数据成功: {len(data)}条")
                return self._transform_data(data)
            else:
                logger.warning(f"⚠️ 股东增减持数据为空")
                return pd.DataFrame()
                
        except Exception as e:
            logger.error(f"❌ 获取股东增减持数据失败: {e}")
            raise
    
    def _transform_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """数据格式转换"""
        try:
            # 添加创建和更新时间
            data['created_at'] = datetime.now()
            data['updated_at'] = datetime.now()
            
            # 数据质量检查
            data = data.dropna(how='all')
            
            return data
            
        except Exception as e:
            logger.error(f"❌ 股东增减持数据转换失败: {e}")
            raise
    
    def get_default_params(self) -> Dict[str, Any]:
        """获取默认查询参数"""
        return {
            'trade_date': (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
        }
