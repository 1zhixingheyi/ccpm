"""
File Version: v1.0
Created Date: 2025-08-31
Last Modified: 2025-08-31
Author: 多专家决策系统实现
Purpose: Tushare财务数据专用客户端 - 基于2000积分优势
Dependencies: tushare、pandas、asyncio
Status: Implementation

Description:
    基于用户2000积分配置优势，实现Tushare财务数据的专业级获取能力。
    重点实现财务指标、三大报表等高价值数据接口。

Change History:
- v1.0 (2025-08-31): 初始版本，实现财务数据核心接口
"""

import asyncio
import logging
from datetime import datetime, date
from typing import Any, Dict, List, Optional, Union
from decimal import Decimal
import pandas as pd

try:
    import tushare as ts
    TUSHARE_AVAILABLE = True
except ImportError:
    TUSHARE_AVAILABLE = False
    ts = None

from L_ADAPTER.base.services.base_adapter import BaseAdapter
from L_ADAPTER.base.models.data_schemas import StandardFinancial, DataSource
from L_ADAPTER.base.models.response_models import DataResponse
from L_ADAPTER.base.exceptions.adapter_exceptions import (
    AdapterError, AuthenticationError, QuotaExceededError
)

logger = logging.getLogger(__name__)


class TushareFinancialClient(BaseAdapter):
    """Tushare财务数据专用客户端
    
    基于用户2000积分配置，提供专业级财务数据获取：
    - 财务指标数据 (fina_indicator)
    - 利润表数据 (income) 
    - 资产负债表 (balancesheet)
    - 现金流量表 (cashflow)
    - 每日基础数据 (daily_basic)
    """
    
    def __init__(self, token: str):
        """初始化Tushare财务客户端
        
        Args:
            token: Tushare Pro API Token
        """
        super().__init__()
        self.token = token
        self.pro_api = None
        self.quota_used_today = 0
        self.daily_quota_limit = 2000  # 用户积分配置
        
        logger.info("Tushare财务数据客户端初始化")
    
    async def initialize(self) -> None:
        """初始化财务数据客户端"""
        if not TUSHARE_AVAILABLE:
            raise AdapterError("Tushare库未安装，请执行: pip install tushare")
        
        try:
            # 设置token并获取API实例
            ts.set_token(self.token)
            self.pro_api = ts.pro_api()
            
            # 测试连接
            test_result = await self._run_sync_in_executor(
                self.pro_api.trade_cal,
                exchange='SSE',
                start_date='20240101',
                end_date='20240101'
            )
            
            if test_result is None or test_result.empty:
                raise AuthenticationError("Tushare", "Token验证失败")
            
            logger.info("Tushare财务数据客户端连接成功")
            
        except Exception as e:
            raise AdapterError(f"Tushare财务客户端初始化失败: {e}") from e
    
    async def get_financial_indicators(self, 
                                     symbol: str,
                                     period: Optional[str] = None,
                                     start_date: Optional[str] = None,
                                     end_date: Optional[str] = None) -> DataResponse[StandardFinancial]:
        """获取财务指标数据 (基于2000积分优势)
        
        Args:
            symbol: 股票代码 (000001.SZ格式)
            period: 报告期 (20231231格式)
            start_date: 开始日期
            end_date: 结束日期
            
        Returns:
            DataResponse[StandardFinancial]: 财务指标数据
        """
        try:
            await self._check_quota()
            
            # 转换股票代码格式
            ts_code = self._convert_symbol_to_tushare(symbol)
            
            # 调用Tushare API
            data = await self._run_sync_in_executor(
                self.pro_api.fina_indicator,
                ts_code=ts_code,
                period=period,
                start_date=start_date,
                end_date=end_date
            )
            
            if data.empty:
                return DataResponse[StandardFinancial](
                    status="success",
                    success=True,
                    data=[],
                    count=0,
                    adapter_name="Tushare财务",
                    timestamp=datetime.now()
                )
            
            # 转换为标准格式
            financial_data = []
            for _, row in data.iterrows():
                financial = StandardFinancial(
                    source=DataSource.TUSHARE,
                    timestamp=datetime.now(),
                    symbol=symbol,
                    period=row['end_date'],
                    
                    # 盈利能力指标
                    roe=Decimal(str(row.get('roe', 0))),  # 净资产收益率
                    roa=Decimal(str(row.get('roa', 0))),  # 总资产收益率
                    gross_profit_margin=Decimal(str(row.get('grossprofit_margin', 0))),
                    
                    # 运营能力指标
                    total_asset_turnover=Decimal(str(row.get('assetsturn', 0))),
                    inventory_turnover=Decimal(str(row.get('inv_turn', 0))),
                    
                    # 偿债能力指标
                    current_ratio=Decimal(str(row.get('current_ratio', 0))),
                    debt_to_equity=Decimal(str(row.get('debt_to_eqt', 0))),
                    
                    # 成长能力指标
                    revenue_growth=Decimal(str(row.get('or_yoy', 0))),
                    profit_growth=Decimal(str(row.get('profit_yoy', 0))),
                    
                    # 估值指标
                    pe_ratio=Decimal(str(row.get('pe', 0))),
                    pb_ratio=Decimal(str(row.get('pb', 0))),
                    
                    # 其他重要指标
                    eps=Decimal(str(row.get('eps', 0))),
                    bps=Decimal(str(row.get('bps', 0)))
                )
                financial_data.append(financial)
            
            self.quota_used_today += 1
            
            return DataResponse[StandardFinancial](
                status="success",
                success=True,
                data=financial_data,
                count=len(financial_data),
                adapter_name="Tushare财务",
                timestamp=datetime.now(),
                processing_time=0.0
            )
            
        except Exception as e:
            logger.error(f"获取财务指标失败: {e}")
            raise
    
    async def get_income_statement(self,
                                 symbol: str,
                                 period: Optional[str] = None) -> DataResponse[Dict]:
        """获取利润表数据 (基于2000积分优势)"""
        try:
            await self._check_quota()
            
            ts_code = self._convert_symbol_to_tushare(symbol)
            
            data = await self._run_sync_in_executor(
                self.pro_api.income,
                ts_code=ts_code,
                period=period
            )
            
            if data.empty:
                return DataResponse[Dict](
                    status="success", success=True, data=[], count=0,
                    adapter_name="Tushare财务", timestamp=datetime.now()
                )
            
            # 转换利润表数据
            income_data = []
            for _, row in data.iterrows():
                income_record = {
                    'symbol': symbol,
                    'period': row['end_date'],
                    'revenue': Decimal(str(row.get('revenue', 0))),           # 营业收入
                    'operating_profit': Decimal(str(row.get('operate_profit', 0))),  # 营业利润
                    'net_profit': Decimal(str(row.get('n_income', 0))),       # 净利润
                    'gross_profit': Decimal(str(row.get('revenue', 0)) - row.get('oper_cost', 0)),
                    'operating_cost': Decimal(str(row.get('oper_cost', 0))),  # 营业成本
                    'sales_expense': Decimal(str(row.get('sales_exp', 0))),   # 销售费用
                    'admin_expense': Decimal(str(row.get('admin_exp', 0))),   # 管理费用
                    'finance_expense': Decimal(str(row.get('fin_exp', 0))),   # 财务费用
                }
                income_data.append(income_record)
            
            self.quota_used_today += 1
            
            return DataResponse[Dict](
                status="success", success=True, data=income_data,
                count=len(income_data), adapter_name="Tushare财务",
                timestamp=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"获取利润表失败: {e}")
            raise
    
    async def get_balance_sheet(self,
                              symbol: str, 
                              period: Optional[str] = None) -> DataResponse[Dict]:
        """获取资产负债表数据 (基于2000积分优势)"""
        try:
            await self._check_quota()
            
            ts_code = self._convert_symbol_to_tushare(symbol)
            
            data = await self._run_sync_in_executor(
                self.pro_api.balancesheet,
                ts_code=ts_code,
                period=period
            )
            
            if data.empty:
                return DataResponse[Dict](
                    status="success", success=True, data=[], count=0,
                    adapter_name="Tushare财务", timestamp=datetime.now()
                )
            
            # 转换资产负债表数据
            balance_data = []
            for _, row in data.iterrows():
                balance_record = {
                    'symbol': symbol,
                    'period': row['end_date'],
                    'total_assets': Decimal(str(row.get('total_assets', 0))),      # 总资产
                    'total_liab': Decimal(str(row.get('total_liab', 0))),          # 总负债
                    'total_equity': Decimal(str(row.get('total_hldr_eqy_exc_min_int', 0))),  # 股东权益
                    'current_assets': Decimal(str(row.get('total_cur_assets', 0))), # 流动资产
                    'current_liab': Decimal(str(row.get('total_cur_liab', 0))),    # 流动负债
                    'cash_equiv': Decimal(str(row.get('money_cap', 0))),           # 货币资金
                    'inventory': Decimal(str(row.get('inventories', 0))),          # 存货
                    'fixed_assets': Decimal(str(row.get('fix_assets', 0))),        # 固定资产
                }
                balance_data.append(balance_record)
            
            self.quota_used_today += 1
            
            return DataResponse[Dict](
                status="success", success=True, data=balance_data,
                count=len(balance_data), adapter_name="Tushare财务",
                timestamp=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"获取资产负债表失败: {e}")
            raise
    
    async def get_daily_basic(self,
                            symbol: Optional[str] = None,
                            trade_date: Optional[str] = None) -> DataResponse[Dict]:
        """获取每日基础数据 - 估值指标 (基于2000积分优势)"""
        try:
            await self._check_quota()
            
            ts_code = self._convert_symbol_to_tushare(symbol) if symbol else None
            
            data = await self._run_sync_in_executor(
                self.pro_api.daily_basic,
                ts_code=ts_code,
                trade_date=trade_date
            )
            
            if data.empty:
                return DataResponse[Dict](
                    status="success", success=True, data=[], count=0,
                    adapter_name="Tushare每日基础", timestamp=datetime.now()
                )
            
            # 转换每日基础数据
            basic_data = []
            for _, row in data.iterrows():
                basic_record = {
                    'symbol': self._convert_tushare_to_symbol(row['ts_code']),
                    'trade_date': row['trade_date'],
                    'pe_ttm': float(row.get('pe_ttm', 0)),       # 滚动市盈率
                    'pb_ratio': float(row.get('pb', 0)),         # 市净率
                    'ps_ttm': float(row.get('ps_ttm', 0)),       # 市销率
                    'dv_ttm': float(row.get('dv_ttm', 0)),       # 股息率
                    'total_mv': float(row.get('total_mv', 0)),   # 总市值
                    'circ_mv': float(row.get('circ_mv', 0)),     # 流通市值
                    'turnover_rate': float(row.get('turnover_rate', 0)),  # 换手率
                    'volume_ratio': float(row.get('volume_ratio', 0)),    # 量比
                }
                basic_data.append(basic_record)
            
            self.quota_used_today += 1
            
            return DataResponse[Dict](
                status="success", success=True, data=basic_data,
                count=len(basic_data), adapter_name="Tushare每日基础",
                timestamp=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"获取每日基础数据失败: {e}")
            raise
    
    async def _check_quota(self) -> None:
        """检查配额使用情况"""
        if self.quota_used_today >= self.daily_quota_limit:
            raise QuotaExceededError(
                f"今日配额已用完: {self.quota_used_today}/{self.daily_quota_limit}"
            )
        
        remaining = self.daily_quota_limit - self.quota_used_today
        if remaining <= 100:
            logger.warning(f"配额即将用完，剩余: {remaining}")
    
    def _convert_symbol_to_tushare(self, symbol: str) -> str:
        """转换股票代码为Tushare格式"""
        if '.' in symbol:
            code, market = symbol.split('.')
            return f"{code}.{market}"
        return symbol
    
    def _convert_tushare_to_symbol(self, ts_code: str) -> str:
        """转换Tushare代码为标准格式"""
        return ts_code  # 已经是标准格式