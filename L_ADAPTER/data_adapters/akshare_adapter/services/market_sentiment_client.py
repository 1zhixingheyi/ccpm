"""
File Version: v1.0
Created Date: 2025-08-31
Last Modified: 2025-08-31
Author: 多专家决策系统 - AKShare补充数据专家
Purpose: AKShare市场情绪数据专用客户端
Dependencies: akshare、pandas、asyncio、base_adapter
Status: Implementation

Description:
    AKShare市场情绪数据专用客户端，专注于涨停板、概念板块、新闻等
    免费且及时的市场情绪指标数据获取，补充Tushare和QMT的数据空白。

Change History:
- v1.0 (2025-08-31): 初始版本，AKShare市场情绪数据专用客户端
"""

import asyncio
import logging
from datetime import datetime, date, timedelta
from typing import Dict, List, Optional, Any, Union
from decimal import Decimal
import pandas as pd

try:
    import akshare as ak
    AKSHARE_AVAILABLE = True
except ImportError:
    AKSHARE_AVAILABLE = False
    ak = None

from L_ADAPTER.base.services.base_adapter import BaseAdapter
from L_ADAPTER.base.interfaces.data_source_interface import IDataSourceAdapter
from L_ADAPTER.base.models.data_schemas import DataSource
from L_ADAPTER.base.models.response_models import DataResponse
from L_ADAPTER.base.models.adapter_models import AdapterConfig
from L_ADAPTER.base.exceptions.adapter_exceptions import (
    AdapterError,
    UnsupportedOperationError,
    ServiceUnavailableError
)
# 导入共享市场数据模型
from shared.models.market_models import MarketSentimentData

logger = logging.getLogger(__name__)



class AKShareMarketSentimentClient(BaseAdapter):
    """AKShare市场情绪数据专用客户端
    
    专注于免费且及时的市场情绪指标：
    - 涨停板数据 (stock_zt_pool_em) - 免费且及时
    - 概念板块数据 (stock_board_concept_name_em) - 最全面免费
    - 股票新闻数据 (stock_news_em) - 唯一免费来源
    - 技术指标数据 (stock_zh_a_hist_163) - 直接计算好的指标
    - 资金流向数据 (stock_individual_fund_flow) - 免费且好用
    
    数据优势：
    - 完全免费，无积分限制
    - 数据更新及时，特别是涨停板和新闻
    - 覆盖面广，补充Tushare和QMT空白
    - 接口稳定，适合生产环境
    """
    
    def __init__(self, config: AdapterConfig):
        """初始化AKShare市场情绪客户端
        
        Args:
            config: 适配器配置
        """
        super().__init__(config)
        
        # 支持的数据类型
        self.supported_data_types = [
            'limit_up',           # 涨停板数据
            'concept_board',      # 概念板块数据  
            'industry_board',     # 行业板块数据
            'stock_news',         # 股票新闻数据
            'technical_indicators', # 技术指标数据
            'fund_flow',          # 资金流向数据
            'lhb_detail',         # 龙虎榜详情
            'lhb_stock_statistic' # 个股龙虎榜统计
        ]
        
        # 缓存配置
        self.cache_ttl = {
            'limit_up': 300,        # 涨停板5分钟缓存
            'concept_board': 3600,  # 概念板块1小时缓存
            'stock_news': 900,      # 新闻15分钟缓存
            'technical_indicators': 1800,  # 技术指标30分钟缓存
            'fund_flow': 600,       # 资金流向10分钟缓存
            'lhb_detail': 1800,     # 龙虎榜详情30分钟缓存
            'lhb_stock_statistic': 3600  # 个股龙虎榜统计1小时缓存
        }
        
        self.logger = logging.getLogger(f"{__name__}.AKShareMarketSentimentClient")
    
    # ============ 生命周期管理 ============
    
    async def _do_initialize(self) -> None:
        """初始化AKShare市场情绪客户端"""
        if not AKSHARE_AVAILABLE:
            raise AdapterError("AKShare库未安装")
        
        try:
            # 测试连接 - 获取交易日历验证
            test_data = await self._run_sync_in_executor(
                ak.tool_trade_date_hist_sina
            )
            
            if test_data is None or test_data.empty:
                raise ServiceUnavailableError("AKShare数据服务")
            
            self.logger.info("AKShare市场情绪客户端初始化成功")
            
        except Exception as e:
            raise AdapterError(f"AKShare市场情绪客户端初始化失败: {e}") from e
    
    # ============ 涨停板数据接口 ============
    
    async def get_limit_up_stocks(self, 
                                trade_date: Optional[date] = None) -> DataResponse[MarketSentimentData]:
        """获取涨停板股票数据
        
        Args:
            trade_date: 交易日期，默认最新交易日
            
        Returns:
            DataResponse[MarketSentimentData]: 涨停板股票数据
        """
        try:
            if trade_date is None:
                trade_date = date.today()
            
            trade_date_str = trade_date.strftime('%Y%m%d')
            
            self.logger.info(f"获取涨停板数据: {trade_date_str}")
            
            # 获取涨停板数据
            limit_up_data = await self._run_sync_in_executor(
                ak.stock_zt_pool_em,
                date=trade_date_str
            )
            
            if limit_up_data.empty:
                return DataResponse[MarketSentimentData](
                    status="success",
                    success=True,
                    data=[],
                    count=0,
                    request_id=f"akshare_limit_up_{trade_date_str}_{datetime.now().isoformat()}",
                    adapter_name=self.config.name,
                    timestamp=datetime.now(),
                    processing_time=0.0
                )
            
            # 转换数据格式
            converted_data = []
            for _, row in limit_up_data.iterrows():
                try:
                    # 构建完整股票代码
                    code = row['代码']
                    symbol = f"{code}.SZ" if code.startswith(('0', '3', '2')) else f"{code}.SH"
                    
                    limit_up_stock = MarketSentimentData(
                        source=DataSource.AKSHARE,
                        timestamp=datetime.now(),
                        data_type='limit_up',
                        trade_date=trade_date_str,
                        symbol=symbol,
                        name=row.get('名称', ''),
                        current_price=Decimal(str(row.get('最新价', 0))),
                        limit_up_price=Decimal(str(row.get('涨停价', 0))),
                        change_pct=Decimal(str(row.get('涨跌幅', 0))),
                        turnover_rate=Decimal(str(row.get('换手率', 0))),
                        volume_ratio=Decimal(str(row.get('量比', 0))),
                        amplitude=Decimal(str(row.get('振幅', 0))),
                        volume=int(row.get('成交量', 0)),
                        amount=Decimal(str(row.get('成交额', 0))),
                        limit_up_time=row.get('首次封板时间', ''),
                        limit_up_count=int(row.get('封板次数', 0)),
                        open_count=int(row.get('打开次数', 0)),
                        concept_theme=row.get('所属概念', ''),
                        industry=row.get('行业', ''),
                        market_cap=Decimal(str(row.get('流通市值', 0))) if row.get('流通市值') else None
                    )
                    
                    converted_data.append(limit_up_stock)
                    
                except Exception as e:
                    self.logger.warning(f"跳过无效涨停板数据: {row.name}, 错误: {e}")
                    continue
            
            return DataResponse[MarketSentimentData](
                status="success",
                success=True,
                data=converted_data,
                count=len(converted_data),
                request_id=f"akshare_limit_up_{trade_date_str}_{datetime.now().isoformat()}",
                adapter_name=self.config.name,
                timestamp=datetime.now(),
                processing_time=0.0
            )
            
        except Exception as e:
            await self._handle_service_error(e, "get_limit_up_stocks", {"trade_date": trade_date})
            raise
    
    async def get_limit_down_stocks(self, 
                                  trade_date: Optional[date] = None) -> DataResponse[MarketSentimentData]:
        """获取跌停板股票数据
        
        Args:
            trade_date: 交易日期，默认最新交易日
            
        Returns:
            DataResponse[MarketSentimentData]: 跌停板股票数据
        """
        try:
            if trade_date is None:
                trade_date = date.today()
            
            trade_date_str = trade_date.strftime('%Y%m%d')
            
            self.logger.info(f"获取跌停板数据: {trade_date_str}")
            
            # 获取跌停板数据
            limit_down_data = await self._run_sync_in_executor(
                ak.stock_dt_pool_em,
                date=trade_date_str
            )
            
            if limit_down_data.empty:
                return DataResponse[MarketSentimentData](
                    status="success",
                    success=True,
                    data=[],
                    count=0,
                    request_id=f"akshare_limit_down_{trade_date_str}_{datetime.now().isoformat()}",
                    adapter_name=self.config.name,
                    timestamp=datetime.now(),
                    processing_time=0.0
                )
            
            # 转换数据格式
            converted_data = []
            for _, row in limit_down_data.iterrows():
                try:
                    code = row['代码']
                    symbol = f"{code}.SZ" if code.startswith(('0', '3', '2')) else f"{code}.SH"
                    
                    limit_down_stock = MarketSentimentData(
                        source=DataSource.AKSHARE,
                        timestamp=datetime.now(),
                        data_type='limit_down',
                        trade_date=trade_date_str,
                        symbol=symbol,
                        name=row.get('名称', ''),
                        current_price=Decimal(str(row.get('最新价', 0))),
                        limit_down_price=Decimal(str(row.get('跌停价', 0))),
                        change_pct=Decimal(str(row.get('涨跌幅', 0))),
                        turnover_rate=Decimal(str(row.get('换手率', 0))),
                        volume_ratio=Decimal(str(row.get('量比', 0))),
                        amplitude=Decimal(str(row.get('振幅', 0))),
                        volume=int(row.get('成交量', 0)),
                        amount=Decimal(str(row.get('成交额', 0))),
                        concept_theme=row.get('所属概念', ''),
                        industry=row.get('行业', ''),
                        market_cap=Decimal(str(row.get('流通市值', 0))) if row.get('流通市值') else None
                    )
                    
                    converted_data.append(limit_down_stock)
                    
                except Exception as e:
                    self.logger.warning(f"跳过无效跌停板数据: {row.name}, 错误: {e}")
                    continue
            
            return DataResponse[MarketSentimentData](
                status="success",
                success=True,
                data=converted_data,
                count=len(converted_data),
                request_id=f"akshare_limit_down_{trade_date_str}_{datetime.now().isoformat()}",
                adapter_name=self.config.name,
                timestamp=datetime.now(),
                processing_time=0.0
            )
            
        except Exception as e:
            await self._handle_service_error(e, "get_limit_down_stocks", {"trade_date": trade_date})
            raise
    
    # ============ 概念板块数据接口 ============
    
    async def get_concept_boards(self) -> DataResponse[MarketSentimentData]:
        """获取概念板块数据
        
        Returns:
            DataResponse[MarketSentimentData]: 概念板块数据
        """
        try:
            self.logger.info("获取概念板块数据")
            
            # 获取概念板块名称和代码
            concept_boards = await self._run_sync_in_executor(
                ak.stock_board_concept_name_em
            )
            
            if concept_boards.empty:
                return DataResponse[MarketSentimentData](
                    status="success", 
                    success=True,
                    data=[],
                    count=0,
                    request_id=f"akshare_concept_boards_{datetime.now().isoformat()}",
                    adapter_name=self.config.name,
                    timestamp=datetime.now(),
                    processing_time=0.0
                )
            
            # 转换数据格式
            converted_data = []
            for _, row in concept_boards.iterrows():
                try:
                    concept_board = MarketSentimentData(
                        source=DataSource.AKSHARE,
                        timestamp=datetime.now(),
                        data_type='concept_board',
                        board_code=row.get('板块代码', ''),
                        board_name=row.get('板块名称', ''),
                        stock_count=int(row.get('包含股票数量', 0)),
                        avg_change_pct=Decimal(str(row.get('平均涨跌幅', 0))),
                        up_count=int(row.get('上涨家数', 0)),
                        down_count=int(row.get('下跌家数', 0)),
                        leader_stock=row.get('龙头股票', ''),
                        leader_change_pct=Decimal(str(row.get('龙头股涨跌幅', 0))) if row.get('龙头股涨跌幅') else None,
                        total_market_cap=Decimal(str(row.get('总市值', 0))) if row.get('总市值') else None,
                        avg_pe_ratio=Decimal(str(row.get('平均市盈率', 0))) if row.get('平均市盈率') else None
                    )
                    
                    converted_data.append(concept_board)
                    
                except Exception as e:
                    self.logger.warning(f"跳过无效概念板块数据: {row.name}, 错误: {e}")
                    continue
            
            return DataResponse[MarketSentimentData](
                status="success",
                success=True,
                data=converted_data,
                count=len(converted_data),
                request_id=f"akshare_concept_boards_{datetime.now().isoformat()}",
                adapter_name=self.config.name,
                timestamp=datetime.now(),
                processing_time=0.0
            )
            
        except Exception as e:
            await self._handle_service_error(e, "get_concept_boards", {})
            raise
    
    async def get_concept_board_stocks(self, 
                                     board_name: str) -> DataResponse[MarketSentimentData]:
        """获取概念板块成分股数据
        
        Args:
            board_name: 板块名称
            
        Returns:
            DataResponse[MarketSentimentData]: 概念板块成分股数据
        """
        try:
            self.logger.info(f"获取概念板块成分股: {board_name}")
            
            # 获取概念板块成分股
            board_stocks = await self._run_sync_in_executor(
                ak.stock_board_concept_cons_em,
                symbol=board_name
            )
            
            if board_stocks.empty:
                return DataResponse[MarketSentimentData](
                    status="success",
                    success=True,
                    data=[],
                    count=0,
                    request_id=f"akshare_concept_stocks_{board_name}_{datetime.now().isoformat()}",
                    adapter_name=self.config.name,
                    timestamp=datetime.now(),
                    processing_time=0.0
                )
            
            # 转换数据格式
            converted_data = []
            for _, row in board_stocks.iterrows():
                try:
                    code = row['代码']
                    symbol = f"{code}.SZ" if code.startswith(('0', '3', '2')) else f"{code}.SH"
                    
                    concept_stock = MarketSentimentData(
                        source=DataSource.AKSHARE,
                        timestamp=datetime.now(),
                        data_type='concept_board_stock',
                        board_name=board_name,
                        symbol=symbol,
                        name=row.get('名称', ''),
                        current_price=Decimal(str(row.get('最新价', 0))),
                        change_pct=Decimal(str(row.get('涨跌幅', 0))),
                        change_amount=Decimal(str(row.get('涨跌额', 0))),
                        volume=int(row.get('成交量', 0)),
                        amount=Decimal(str(row.get('成交额', 0))),
                        amplitude=Decimal(str(row.get('振幅', 0))),
                        highest=Decimal(str(row.get('最高', 0))),
                        lowest=Decimal(str(row.get('最低', 0))),
                        open_price=Decimal(str(row.get('今开', 0))),
                        yesterday_close=Decimal(str(row.get('昨收', 0))),
                        turnover_rate=Decimal(str(row.get('换手率', 0))),
                        pe_ratio=Decimal(str(row.get('市盈率', 0))) if row.get('市盈率') else None,
                        market_cap=Decimal(str(row.get('流通市值', 0))) if row.get('流通市值') else None
                    )
                    
                    converted_data.append(concept_stock)
                    
                except Exception as e:
                    self.logger.warning(f"跳过无效概念股数据: {row.name}, 错误: {e}")
                    continue
            
            return DataResponse[MarketSentimentData](
                status="success",
                success=True,
                data=converted_data,
                count=len(converted_data),
                request_id=f"akshare_concept_stocks_{board_name}_{datetime.now().isoformat()}",
                adapter_name=self.config.name,
                timestamp=datetime.now(),
                processing_time=0.0
            )
            
        except Exception as e:
            await self._handle_service_error(e, "get_concept_board_stocks", {"board_name": board_name})
            raise
    
    # ============ 股票新闻数据接口 ============
    
    async def get_stock_news(self, 
                           symbol: Optional[str] = None,
                           limit: int = 100) -> DataResponse[MarketSentimentData]:
        """获取股票新闻数据
        
        Args:
            symbol: 股票代码，为None时获取市场新闻
            limit: 新闻数量限制
            
        Returns:
            DataResponse[MarketSentimentData]: 股票新闻数据
        """
        try:
            if symbol:
                code = symbol.split('.')[0] 
                self.logger.info(f"获取股票新闻: {symbol}")
                
                # 获取个股新闻
                news_data = await self._run_sync_in_executor(
                    ak.stock_news_em,
                    symbol=code
                )
            else:
                self.logger.info("获取市场新闻")
                
                # 获取A股市场新闻
                news_data = await self._run_sync_in_executor(
                    ak.stock_news_em
                )
            
            if news_data.empty:
                return DataResponse[MarketSentimentData](
                    status="success",
                    success=True, 
                    data=[],
                    count=0,
                    request_id=f"akshare_news_{symbol or 'market'}_{datetime.now().isoformat()}",
                    adapter_name=self.config.name,
                    timestamp=datetime.now(),
                    processing_time=0.0
                )
            
            # 限制新闻数量
            news_data = news_data.head(limit)
            
            # 转换数据格式
            converted_data = []
            for _, row in news_data.iterrows():
                try:
                    news_item = MarketSentimentData(
                        source=DataSource.AKSHARE,
                        timestamp=datetime.now(),
                        data_type='stock_news',
                        target_symbol=symbol or 'market',
                        news_title=row.get('新闻标题', ''),
                        news_content=row.get('新闻内容', ''),
                        publish_time=row.get('发布时间', ''),
                        news_source=row.get('新闻来源', ''),
                        news_url=row.get('新闻链接', ''),
                        related_stocks=row.get('相关股票', ''),
                        sentiment_score=self._analyze_news_sentiment(
                            row.get('新闻标题', ''), 
                            row.get('新闻内容', '')
                        )
                    )
                    
                    converted_data.append(news_item)
                    
                except Exception as e:
                    self.logger.warning(f"跳过无效新闻数据: {row.name}, 错误: {e}")
                    continue
            
            return DataResponse[MarketSentimentData](
                status="success",
                success=True,
                data=converted_data,
                count=len(converted_data),
                request_id=f"akshare_news_{symbol or 'market'}_{datetime.now().isoformat()}",
                adapter_name=self.config.name,
                timestamp=datetime.now(),
                processing_time=0.0
            )
            
        except Exception as e:
            await self._handle_service_error(e, "get_stock_news", {"symbol": symbol})
            raise
    
    def _analyze_news_sentiment(self, title: str, content: str) -> float:
        """简单的新闻情感分析
        
        Args:
            title: 新闻标题
            content: 新闻内容
            
        Returns:
            float: 情感分数 (-1到1，负数悲观，正数乐观)
        """
        # 简单的关键词情感分析
        positive_words = [
            '上涨', '增长', '利好', '突破', '创新', '盈利', '分红', 
            '重组', '合作', '发展', '机遇', '成功', '优秀'
        ]
        
        negative_words = [
            '下跌', '下降', '利空', '亏损', '风险', '减持', 
            '退市', '停牌', '调查', '违规', '亏本', '困难'
        ]
        
        text = (title + ' ' + content).lower()
        
        positive_count = sum(1 for word in positive_words if word in text)
        negative_count = sum(1 for word in negative_words if word in text)
        
        total_count = positive_count + negative_count
        if total_count == 0:
            return 0.0
        
        return (positive_count - negative_count) / total_count
    
    # ============ 资金流向数据接口 ============
    
    async def get_fund_flow(self, 
                          symbol: str,
                          period: str = "daily") -> DataResponse[MarketSentimentData]:
        """获取资金流向数据
        
        Args:
            symbol: 股票代码
            period: 周期 ('daily', 'realtime')
            
        Returns:
            DataResponse[MarketSentimentData]: 资金流向数据
        """
        try:
            code = symbol.split('.')[0]
            market = 'sh' if symbol.endswith('.SH') else 'sz'
            
            self.logger.info(f"获取资金流向数据: {symbol}, 周期={period}")
            
            if period == 'daily':
                # 获取历史资金流向
                fund_flow_data = await self._run_sync_in_executor(
                    ak.stock_individual_fund_flow_hist,
                    stock=code,
                    market=market
                )
            else:
                # 获取实时资金流向
                fund_flow_data = await self._run_sync_in_executor(
                    ak.stock_individual_fund_flow,
                    stock=code,
                    market=market
                )
            
            if fund_flow_data.empty:
                return DataResponse[MarketSentimentData](
                    status="success",
                    success=True,
                    data=[],
                    count=0,
                    request_id=f"akshare_fund_flow_{symbol}_{period}_{datetime.now().isoformat()}",
                    adapter_name=self.config.name,
                    timestamp=datetime.now(),
                    processing_time=0.0
                )
            
            # 转换数据格式
            converted_data = []
            for _, row in fund_flow_data.iterrows():
                try:
                    fund_flow_item = MarketSentimentData(
                        source=DataSource.AKSHARE,
                        timestamp=datetime.now(),
                        data_type='fund_flow',
                        symbol=symbol,
                        period=period,
                        trade_date=row.get('日期', ''),
                        main_net_inflow=Decimal(str(row.get('主力净流入', 0))),
                        main_net_inflow_rate=Decimal(str(row.get('主力净流入率', 0))),
                        super_large_net_inflow=Decimal(str(row.get('超大单净流入', 0))),
                        large_net_inflow=Decimal(str(row.get('大单净流入', 0))),
                        medium_net_inflow=Decimal(str(row.get('中单净流入', 0))),
                        small_net_inflow=Decimal(str(row.get('小单净流入', 0))),
                        close_price=Decimal(str(row.get('收盘价', 0))),
                        change_pct=Decimal(str(row.get('涨跌幅', 0)))
                    )
                    
                    converted_data.append(fund_flow_item)
                    
                except Exception as e:
                    self.logger.warning(f"跳过无效资金流向数据: {row.name}, 错误: {e}")
                    continue
            
            return DataResponse[MarketSentimentData](
                status="success", 
                success=True,
                data=converted_data,
                count=len(converted_data),
                request_id=f"akshare_fund_flow_{symbol}_{period}_{datetime.now().isoformat()}",
                adapter_name=self.config.name,
                timestamp=datetime.now(),
                processing_time=0.0
            )
            
        except Exception as e:
            await self._handle_service_error(e, "get_fund_flow", {"symbol": symbol, "period": period})
            raise

    # ============ 龙虎榜数据接口 ============

    async def get_lhb_detail(self, 
                            start_date: str,
                            end_date: str) -> DataResponse[MarketSentimentData]:
        """获取龙虎榜详情数据
        
        Args:
            start_date: 开始日期 (YYYYMMDD格式)
            end_date: 结束日期 (YYYYMMDD格式)
            
        Returns:
            DataResponse[MarketSentimentData]: 龙虎榜详情数据
        """
        try:
            self.logger.info(f"获取龙虎榜详情: {start_date} - {end_date}")
            
            # 获取龙虎榜详情
            lhb_data = await self._run_sync_in_executor(
                ak.stock_lhb_detail_em,
                start_date=start_date,
                end_date=end_date
            )
            
            if lhb_data.empty:
                return DataResponse[MarketSentimentData](
                    status="success",
                    success=True,
                    data=[],
                    count=0,
                    request_id=f"akshare_lhb_detail_{start_date}_{end_date}_{datetime.now().isoformat()}",
                    adapter_name=self.config.name,
                    timestamp=datetime.now(),
                    processing_time=0.0
                )
            
            # 转换数据格式
            converted_data = []
            for _, row in lhb_data.iterrows():
                try:
                    lhb_item = MarketSentimentData(
                        source=DataSource.AKSHARE,
                        timestamp=datetime.now(),
                        data_type='lhb_detail',
                        symbol=row.get('代码', ''),
                        name=row.get('名称', ''),
                        trade_date=row.get('上榜日', ''),
                        lhb_net_amount=Decimal(str(row.get('龙虎榜净买额', 0))),
                        lhb_buy_amount=Decimal(str(row.get('龙虎榜买入额', 0))),
                        lhb_sell_amount=Decimal(str(row.get('龙虎榜卖出额', 0))),
                        lhb_turnover=Decimal(str(row.get('龙虎榜成交额', 0))),
                        total_turnover=Decimal(str(row.get('市场总成交额', 0))),
                        net_amount_ratio=Decimal(str(row.get('净买额占总成交比', 0))),
                        turnover_ratio=Decimal(str(row.get('成交额占总成交比', 0))),
                        close_price=Decimal(str(row.get('收盘价', 0))),
                        change_pct=Decimal(str(row.get('涨跌幅', 0))),
                        lhb_reason=row.get('上榜原因', '')
                    )
                    
                    converted_data.append(lhb_item)
                    
                except Exception as e:
                    self.logger.warning(f"跳过无效龙虎榜数据: {row.name}, 错误: {e}")
                    continue
            
            return DataResponse[MarketSentimentData](
                status="success",
                success=True,
                data=converted_data,
                count=len(converted_data),
                request_id=f"akshare_lhb_detail_{start_date}_{end_date}_{datetime.now().isoformat()}",
                adapter_name=self.config.name,
                timestamp=datetime.now(),
                processing_time=0.0
            )
            
        except Exception as e:
            await self._handle_service_error(e, "get_lhb_detail", {
                "start_date": start_date, "end_date": end_date
            })
            raise

    async def get_lhb_stock_statistic(self, 
                                     symbol: str) -> DataResponse[MarketSentimentData]:
        """获取个股龙虎榜统计
        
        Args:
            symbol: 股票代码
            
        Returns:
            DataResponse[MarketSentimentData]: 个股龙虎榜统计数据
        """
        try:
            code = symbol.split('.')[0]
            self.logger.info(f"获取个股龙虎榜统计: {symbol}")
            
            # 获取个股龙虎榜统计
            lhb_stat_data = await self._run_sync_in_executor(
                ak.stock_lhb_stock_statistic_em,
                symbol=code
            )
            
            if lhb_stat_data.empty:
                return DataResponse[MarketSentimentData](
                    status="success",
                    success=True,
                    data=[],
                    count=0,
                    request_id=f"akshare_lhb_stock_{symbol}_{datetime.now().isoformat()}",
                    adapter_name=self.config.name,
                    timestamp=datetime.now(),
                    processing_time=0.0
                )
            
            # 转换数据格式
            converted_data = []
            for _, row in lhb_stat_data.iterrows():
                try:
                    lhb_stat_item = MarketSentimentData(
                        source=DataSource.AKSHARE,
                        timestamp=datetime.now(),
                        data_type='lhb_stock_statistic',
                        symbol=symbol,
                        trade_date=row.get('上榜日', ''),
                        lhb_times=int(row.get('上榜次数', 0)),
                        lhb_net_amount=Decimal(str(row.get('龙虎榜净买额', 0))),
                        lhb_buy_amount=Decimal(str(row.get('龙虎榜买入额', 0))),
                        lhb_sell_amount=Decimal(str(row.get('龙虎榜卖出额', 0))),
                        avg_change_pct=Decimal(str(row.get('平均涨跌幅', 0))),
                        lhb_reason=row.get('上榜原因', '')
                    )
                    
                    converted_data.append(lhb_stat_item)
                    
                except Exception as e:
                    self.logger.warning(f"跳过无效龙虎榜统计数据: {row.name}, 错误: {e}")
                    continue
            
            return DataResponse[MarketSentimentData](
                status="success",
                success=True,
                data=converted_data,
                count=len(converted_data),
                request_id=f"akshare_lhb_stock_{symbol}_{datetime.now().isoformat()}",
                adapter_name=self.config.name,
                timestamp=datetime.now(),
                processing_time=0.0
            )
            
        except Exception as e:
            await self._handle_service_error(e, "get_lhb_stock_statistic", {"symbol": symbol})
            raise
    
    # ============ 健康检查 ============
    
    async def health_check(self) -> Dict[str, Any]:
        """市场情绪数据健康检查"""
        try:
            # 测试涨停板数据获取
            test_date = date.today().strftime('%Y%m%d')
            test_data = await self._run_sync_in_executor(
                ak.stock_zt_pool_em,
                date=test_date
            )
            
            return {
                'is_healthy': True,
                'message': 'AKShare市场情绪数据服务正常',
                'supported_data_types': self.supported_data_types,
                'test_result': f"涨停板数据获取成功，共{len(test_data)}只股票" if not test_data.empty else "今日暂无涨停板股票",
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {
                'is_healthy': False,
                'message': f'AKShare市场情绪数据服务异常: {e}',
                'supported_data_types': self.supported_data_types,
                'timestamp': datetime.now().isoformat()
            }


# ============ 工厂函数 ============

def create_market_sentiment_client(
    cache_enabled: bool = True,
    cache_ttl: int = 300
) -> AKShareMarketSentimentClient:
    """创建AKShare市场情绪客户端
    
    Args:
        cache_enabled: 是否启用缓存
        cache_ttl: 缓存TTL(秒)
        
    Returns:
        AKShareMarketSentimentClient: 市场情绪客户端实例
    """
    config = AdapterConfig(
        name="akshare_market_sentiment",
        enabled=True,
        cache_enabled=cache_enabled,
        cache_ttl=cache_ttl,
        custom_params={}
    )
    
    return AKShareMarketSentimentClient(config)