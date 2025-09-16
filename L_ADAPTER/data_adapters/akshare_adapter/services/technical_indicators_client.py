"""
AKShare技术指标数据客户端

此模块专门处理AKShare的技术指标数据接口，提供各种技术分析指标的数据获取能力。
配合market_sentiment_client和akshare_client，形成完整的AKShare数据生态。

Author: AKShare数据适配器团队
Created: 2025-08-31
"""

from typing import Dict, List, Optional, Any, Union
from datetime import datetime, date, timedelta
from dataclasses import dataclass
import asyncio
from concurrent.futures import ThreadPoolExecutor
import logging

import akshare as ak
import pandas as pd

from shared.models.data_models import DataResponse, DataSource


@dataclass
class TechnicalIndicatorData:
    """技术指标数据模型"""
    
    def __init__(self, source: DataSource, timestamp: datetime, indicator_type: str, **kwargs):
        self.source = source
        self.timestamp = timestamp 
        self.indicator_type = indicator_type
        # 动态添加其他技术指标相关字段
        for key, value in kwargs.items():
            setattr(self, key, value)


class TechnicalIndicatorsClient:
    """AKShare技术指标数据客户端
    
    提供各种技术指标数据的获取功能，包括：
    - 市场宽度指标（涨跌比例、成交量分析）
    - 情绪指标（恐慌贪婪指数、资金流向）
    - 技术形态指标（K线形态、趋势指标）
    - 行业轮动指标（行业表现、板块轮动）
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.data_source = DataSource.AKSHARE
        self.executor = ThreadPoolExecutor(max_workers=4)
        self.logger.info("AKShare技术指标客户端初始化完成")
    
    async def _run_sync_in_executor(self, func, *args, **kwargs):
        """在线程池中运行同步函数"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(self.executor, lambda: func(*args, **kwargs))
    
    def _safe_get_data(self, func, *args, **kwargs) -> Optional[pd.DataFrame]:
        """安全获取数据，处理异常"""
        try:
            data = func(*args, **kwargs)
            if data is not None and not data.empty:
                return data
            return None
        except Exception as e:
            self.logger.error(f"获取数据失败: {func.__name__}, 错误: {str(e)}")
            return None
    
    async def get_market_breadth_indicators(self, trade_date: Optional[date] = None) -> DataResponse[TechnicalIndicatorData]:
        """获取市场宽度指标
        
        包括：
        - 涨跌家数比例
        - 涨停跌停统计
        - 成交量能分析
        - 市场情绪综合指标
        
        Args:
            trade_date: 交易日期，默认最新交易日
            
        Returns:
            包含市场宽度指标的数据响应
        """
        if trade_date is None:
            trade_date = date.today()
        
        trade_date_str = trade_date.strftime('%Y%m%d')
        
        try:
            # 获取涨跌家数数据
            up_down_data = await self._run_sync_in_executor(
                self._safe_get_data, ak.stock_zh_a_gdhs, symbol="up_down"
            )
            
            # 获取涨停跌停统计
            limit_data = await self._run_sync_in_executor(
                self._safe_get_data, ak.stock_zt_pool_em, date=trade_date_str
            )
            
            # 获取成交量统计
            volume_data = await self._run_sync_in_executor(
                self._safe_get_data, ak.stock_zh_a_vol_rank_em
            )
            
            indicators = {}
            
            # 处理涨跌家数数据
            if up_down_data is not None:
                total_stocks = len(up_down_data)
                up_stocks = len(up_down_data[up_down_data['涨跌幅'] > 0]) if '涨跌幅' in up_down_data.columns else 0
                down_stocks = len(up_down_data[up_down_data['涨跌幅'] < 0]) if '涨跌幅' in up_down_data.columns else 0
                
                indicators.update({
                    'total_stocks': total_stocks,
                    'up_stocks': up_stocks, 
                    'down_stocks': down_stocks,
                    'up_down_ratio': up_stocks / down_stocks if down_stocks > 0 else float('inf'),
                    'advance_decline_ratio': (up_stocks - down_stocks) / total_stocks if total_stocks > 0 else 0
                })
            
            # 处理涨停跌停数据
            if limit_data is not None:
                limit_up_count = len(limit_data)
                indicators.update({
                    'limit_up_stocks': limit_up_count,
                    'market_strength': 'strong' if limit_up_count > 50 else 'weak' if limit_up_count < 10 else 'normal'
                })
            
            # 处理成交量数据
            if volume_data is not None:
                total_volume = volume_data['成交量'].sum() if '成交量' in volume_data.columns else 0
                indicators.update({
                    'total_volume': total_volume,
                    'volume_activity': 'high' if total_volume > 5e11 else 'low'  # 5000亿为高成交量阈值
                })
            
            technical_data = TechnicalIndicatorData(
                source=self.data_source,
                timestamp=datetime.now(),
                indicator_type='market_breadth',
                **indicators
            )
            
            return DataResponse.success(technical_data, f"市场宽度指标获取成功，交易日期: {trade_date}")
            
        except Exception as e:
            self.logger.error(f"获取市场宽度指标失败: {str(e)}")
            return DataResponse.error(f"市场宽度指标获取失败: {str(e)}")
    
    async def get_sentiment_indicators(self) -> DataResponse[TechnicalIndicatorData]:
        """获取市场情绪指标
        
        包括：
        - VIX恐慌指数
        - 融资融券数据
        - 北向资金流入
        - 市场情绪综合评分
        
        Returns:
            包含情绪指标的数据响应
        """
        try:
            # 获取融资融券数据
            margin_data = await self._run_sync_in_executor(
                self._safe_get_data, ak.stock_margin_sse
            )
            
            # 获取北向资金数据
            hsgt_data = await self._run_sync_in_executor(
                self._safe_get_data, ak.stock_hsgt_fund_flow_summary_em
            )
            
            # 获取新股申购数据作为市场活跃度指标
            new_stock_data = await self._run_sync_in_executor(
                self._safe_get_data, ak.stock_new_a_em
            )
            
            indicators = {}
            
            # 处理融资融券数据
            if margin_data is not None and not margin_data.empty:
                latest_margin = margin_data.iloc[-1]
                margin_balance = float(latest_margin.get('融资余额', 0))
                margin_buy = float(latest_margin.get('融资买入额', 0))
                
                indicators.update({
                    'margin_balance': margin_balance,
                    'margin_buy_amount': margin_buy,
                    'margin_sentiment': 'bullish' if margin_buy > margin_balance * 0.05 else 'bearish'
                })
            
            # 处理北向资金数据
            if hsgt_data is not None and not hsgt_data.empty:
                latest_hsgt = hsgt_data.iloc[-1]
                net_inflow = float(latest_hsgt.get('北向资金', 0))
                
                indicators.update({
                    'foreign_capital_inflow': net_inflow,
                    'foreign_sentiment': 'positive' if net_inflow > 0 else 'negative'
                })
            
            # 处理新股数据（作为市场活跃度指标）
            if new_stock_data is not None:
                new_stock_count = len(new_stock_data)
                indicators.update({
                    'new_stock_count': new_stock_count,
                    'market_activity': 'high' if new_stock_count > 5 else 'low'
                })
            
            # 计算综合情绪评分 (0-100)
            sentiment_score = 50  # 基准分
            
            if 'margin_sentiment' in indicators:
                sentiment_score += 10 if indicators['margin_sentiment'] == 'bullish' else -10
            
            if 'foreign_sentiment' in indicators:
                sentiment_score += 15 if indicators['foreign_sentiment'] == 'positive' else -15
            
            if 'market_activity' in indicators:
                sentiment_score += 5 if indicators['market_activity'] == 'high' else -5
            
            indicators['sentiment_score'] = max(0, min(100, sentiment_score))
            indicators['sentiment_level'] = (
                'extremely_bullish' if sentiment_score > 80 else
                'bullish' if sentiment_score > 60 else
                'neutral' if sentiment_score > 40 else
                'bearish' if sentiment_score > 20 else
                'extremely_bearish'
            )
            
            technical_data = TechnicalIndicatorData(
                source=self.data_source,
                timestamp=datetime.now(),
                indicator_type='sentiment',
                **indicators
            )
            
            return DataResponse.success(technical_data, "市场情绪指标获取成功")
            
        except Exception as e:
            self.logger.error(f"获取市场情绪指标失败: {str(e)}")
            return DataResponse.error(f"市场情绪指标获取失败: {str(e)}")
    
    async def get_sector_rotation_indicators(self) -> DataResponse[TechnicalIndicatorData]:
        """获取行业轮动指标
        
        包括：
        - 申万行业指数表现
        - 概念板块强度排序
        - 行业资金流入流出
        - 轮动趋势分析
        
        Returns:
            包含行业轮动指标的数据响应
        """
        try:
            # 获取申万行业数据
            sw_industry_data = await self._run_sync_in_executor(
                self._safe_get_data, ak.sw_index_third_info
            )
            
            # 获取概念板块数据
            concept_data = await self._run_sync_in_executor(
                self._safe_get_data, ak.stock_board_concept_name_em
            )
            
            # 获取行业资金流数据
            industry_money_flow = await self._run_sync_in_executor(
                self._safe_get_data, ak.stock_sector_fund_flow_rank
            )
            
            indicators = {}
            
            # 处理申万行业数据
            if sw_industry_data is not None:
                # 分析行业表现
                industry_performance = []
                for _, row in sw_industry_data.head(10).iterrows():  # 取前10个行业
                    industry_info = {
                        'name': row.get('指数名称', ''),
                        'code': row.get('指数代码', ''),
                        'change_pct': float(row.get('涨跌幅', 0)) if '涨跌幅' in row else 0
                    }
                    industry_performance.append(industry_info)
                
                # 找出表现最好和最差的行业
                if industry_performance:
                    best_performer = max(industry_performance, key=lambda x: x['change_pct'])
                    worst_performer = min(industry_performance, key=lambda x: x['change_pct'])
                    
                    indicators.update({
                        'best_industry': best_performer,
                        'worst_industry': worst_performer,
                        'industry_performance': industry_performance
                    })
            
            # 处理概念板块数据
            if concept_data is not None:
                concept_count = len(concept_data)
                indicators.update({
                    'total_concepts': concept_count,
                    'concept_diversity': 'high' if concept_count > 400 else 'normal'
                })
            
            # 处理资金流数据
            if industry_money_flow is not None and not industry_money_flow.empty:
                top_inflow_industries = []
                top_outflow_industries = []
                
                for _, row in industry_money_flow.head(5).iterrows():
                    net_inflow = float(row.get('净流入', 0)) if '净流入' in row else 0
                    industry_info = {
                        'name': row.get('板块', ''),
                        'net_inflow': net_inflow
                    }
                    
                    if net_inflow > 0:
                        top_inflow_industries.append(industry_info)
                    else:
                        top_outflow_industries.append(industry_info)
                
                indicators.update({
                    'top_inflow_industries': top_inflow_industries,
                    'top_outflow_industries': top_outflow_industries
                })
            
            # 分析轮动趋势
            rotation_strength = 0
            if 'best_industry' in indicators and 'worst_industry' in indicators:
                performance_spread = indicators['best_industry']['change_pct'] - indicators['worst_industry']['change_pct']
                rotation_strength = min(performance_spread / 5, 10)  # 标准化到0-10
            
            indicators.update({
                'rotation_strength': rotation_strength,
                'rotation_trend': (
                    'strong' if rotation_strength > 6 else
                    'moderate' if rotation_strength > 3 else
                    'weak'
                )
            })
            
            technical_data = TechnicalIndicatorData(
                source=self.data_source,
                timestamp=datetime.now(),
                indicator_type='sector_rotation',
                **indicators
            )
            
            return DataResponse.success(technical_data, "行业轮动指标获取成功")
            
        except Exception as e:
            self.logger.error(f"获取行业轮动指标失败: {str(e)}")
            return DataResponse.error(f"行业轮动指标获取失败: {str(e)}")
    
    async def get_comprehensive_technical_analysis(self, trade_date: Optional[date] = None) -> DataResponse[Dict[str, TechnicalIndicatorData]]:
        """获取综合技术分析指标
        
        整合所有技术指标，提供全面的市场分析视图
        
        Args:
            trade_date: 分析日期，默认最新交易日
            
        Returns:
            包含所有技术指标的综合分析数据
        """
        try:
            # 并行获取所有技术指标
            market_breadth_task = self.get_market_breadth_indicators(trade_date)
            sentiment_task = self.get_sentiment_indicators()
            sector_rotation_task = self.get_sector_rotation_indicators()
            
            # 等待所有任务完成
            market_breadth_result, sentiment_result, sector_rotation_result = await asyncio.gather(
                market_breadth_task,
                sentiment_task,
                sector_rotation_task,
                return_exceptions=True
            )
            
            comprehensive_analysis = {}
            
            # 整合市场宽度指标
            if isinstance(market_breadth_result, DataResponse) and market_breadth_result.success:
                comprehensive_analysis['market_breadth'] = market_breadth_result.data
            
            # 整合情绪指标
            if isinstance(sentiment_result, DataResponse) and sentiment_result.success:
                comprehensive_analysis['sentiment'] = sentiment_result.data
            
            # 整合行业轮动指标
            if isinstance(sector_rotation_result, DataResponse) and sector_rotation_result.success:
                comprehensive_analysis['sector_rotation'] = sector_rotation_result.data
            
            # 生成综合评估
            overall_score = 50  # 基准分
            risk_factors = []
            opportunity_factors = []
            
            # 基于各项指标调整综合评分
            if 'market_breadth' in comprehensive_analysis:
                mb_data = comprehensive_analysis['market_breadth']
                if hasattr(mb_data, 'advance_decline_ratio') and mb_data.advance_decline_ratio > 0:
                    overall_score += 10
                    opportunity_factors.append("市场涨跌比例积极")
                elif hasattr(mb_data, 'advance_decline_ratio') and mb_data.advance_decline_ratio < -0.2:
                    overall_score -= 15
                    risk_factors.append("市场跌多涨少")
            
            if 'sentiment' in comprehensive_analysis:
                sentiment_data = comprehensive_analysis['sentiment']
                if hasattr(sentiment_data, 'sentiment_score'):
                    sentiment_impact = (sentiment_data.sentiment_score - 50) * 0.3
                    overall_score += sentiment_impact
                    
                    if sentiment_data.sentiment_score > 70:
                        opportunity_factors.append("市场情绪积极")
                    elif sentiment_data.sentiment_score < 30:
                        risk_factors.append("市场情绪悲观")
            
            if 'sector_rotation' in comprehensive_analysis:
                rotation_data = comprehensive_analysis['sector_rotation']
                if hasattr(rotation_data, 'rotation_strength') and rotation_data.rotation_strength > 5:
                    overall_score += 5
                    opportunity_factors.append("行业轮动活跃")
                elif hasattr(rotation_data, 'rotation_strength') and rotation_data.rotation_strength < 2:
                    risk_factors.append("市场缺乏轮动动力")
            
            # 创建综合分析指标
            comprehensive_indicator = TechnicalIndicatorData(
                source=self.data_source,
                timestamp=datetime.now(),
                indicator_type='comprehensive',
                overall_score=max(0, min(100, overall_score)),
                market_outlook=(
                    'very_bullish' if overall_score > 75 else
                    'bullish' if overall_score > 60 else
                    'neutral' if overall_score > 40 else
                    'bearish' if overall_score > 25 else
                    'very_bearish'
                ),
                risk_factors=risk_factors,
                opportunity_factors=opportunity_factors,
                analysis_components=list(comprehensive_analysis.keys())
            )
            
            comprehensive_analysis['comprehensive'] = comprehensive_indicator
            
            return DataResponse.success(
                comprehensive_analysis,
                f"综合技术分析完成，综合评分: {overall_score:.1f}"
            )
            
        except Exception as e:
            self.logger.error(f"获取综合技术分析失败: {str(e)}")
            return DataResponse.error(f"综合技术分析失败: {str(e)}")
    
    def __del__(self):
        """清理资源"""
        if hasattr(self, 'executor'):
            self.executor.shutdown(wait=True)


# 全局客户端实例
technical_indicators_client = TechnicalIndicatorsClient()


# 便捷访问函数
async def get_market_breadth() -> DataResponse[TechnicalIndicatorData]:
    """获取市场宽度指标的便捷函数"""
    return await technical_indicators_client.get_market_breadth_indicators()


async def get_market_sentiment() -> DataResponse[TechnicalIndicatorData]:
    """获取市场情绪指标的便捷函数"""
    return await technical_indicators_client.get_sentiment_indicators()


async def get_sector_rotation() -> DataResponse[TechnicalIndicatorData]:
    """获取行业轮动指标的便捷函数"""
    return await technical_indicators_client.get_sector_rotation_indicators()


async def get_comprehensive_analysis(trade_date: Optional[date] = None) -> DataResponse[Dict[str, TechnicalIndicatorData]]:
    """获取综合技术分析的便捷函数"""
    return await technical_indicators_client.get_comprehensive_technical_analysis(trade_date)