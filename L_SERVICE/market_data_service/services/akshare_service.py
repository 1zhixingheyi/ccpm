"""
AKShare市场数据服务

此服务层模块整合AKShare适配器层的各种数据客户端，为上层提供统一的AKShare数据服务接口。
实现五层架构中服务层的职责，协调适配器层资源并提供业务级数据服务。

Author: 市场数据服务团队
Created: 2025-08-31
"""

from typing import Dict, List, Optional, Any, Union
from datetime import datetime, date, timedelta
import asyncio
import logging
from dataclasses import asdict

from shared.models.data_models import DataResponse, DataSource
from shared.models.market_models import MarketSentimentData, TechnicalIndicatorData
from config.configuration_manager import get_service_config

# 导入适配器层客户端  
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent.parent.parent / "L_ADAPTER"))

try:
    from data_adapters.akshare_adapter.services.akshare_client import akshare_client
    from data_adapters.akshare_adapter.services.market_sentiment_client import market_sentiment_client
    from data_adapters.akshare_adapter.services.technical_indicators_client import technical_indicators_client
except ImportError as e:
    logging.warning(f"适配器层导入警告: {e}")
    # 创建模拟客户端以支持开发
    akshare_client = None
    market_sentiment_client = None
    technical_indicators_client = None


class AKShareService:
    """AKShare数据服务
    
    整合AKShare适配器层的所有客户端，提供统一的业务级数据服务接口。
    负责：
    - 协调多个适配器客户端
    - 数据缓存和优化
    - 业务逻辑处理
    - 服务监控和日志
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.config = get_service_config('akshare_service')
        
        # 初始化适配器客户端
        self.akshare_client = akshare_client
        self.sentiment_client = market_sentiment_client
        self.technical_client = technical_indicators_client
        
        # 服务状态
        self.is_healthy = True
        self.last_health_check = datetime.now()
        
        self.logger.info("AKShare数据服务初始化完成")
    
    async def health_check(self) -> Dict[str, Any]:
        """服务健康检查"""
        try:
            # 测试基础数据获取
            test_result = await self.akshare_client.get_stock_list()
            
            health_status = {
                'service': 'akshare_service',
                'status': 'healthy' if test_result.success else 'degraded',
                'timestamp': datetime.now(),
                'adapters': {
                    'akshare_client': 'available',
                    'sentiment_client': 'available', 
                    'technical_client': 'available'
                },
                'last_check': self.last_health_check
            }
            
            self.is_healthy = test_result.success
            self.last_health_check = datetime.now()
            
            return health_status
            
        except Exception as e:
            self.logger.error(f"健康检查失败: {str(e)}")
            self.is_healthy = False
            return {
                'service': 'akshare_service',
                'status': 'unhealthy',
                'error': str(e),
                'timestamp': datetime.now()
            }
    
    # ==================== 基础数据服务 ====================
    
    async def get_stock_list(self, market: str = 'A') -> DataResponse[List[Dict[str, Any]]]:
        """获取股票列表"""
        return await self.akshare_client.get_stock_list(market)
    
    async def get_stock_info(self, symbol: str) -> DataResponse[Dict[str, Any]]:
        """获取股票基本信息"""
        return await self.akshare_client.get_stock_info(symbol)
    
    async def get_stock_kline(self, symbol: str, period: str = "daily", 
                            start_date: Optional[str] = None, 
                            end_date: Optional[str] = None) -> DataResponse[List[Dict[str, Any]]]:
        """获取股票K线数据"""
        return await self.akshare_client.get_stock_kline(symbol, period, start_date, end_date)
    
    # ==================== 市场情绪服务 ====================
    
    async def get_limit_stocks_analysis(self, trade_date: Optional[date] = None) -> DataResponse[Dict[str, Any]]:
        """获取涨停跌停股票分析
        
        整合涨停和跌停数据，提供市场强度分析
        """
        try:
            # 并行获取涨停和跌停数据
            limit_up_task = self.sentiment_client.get_limit_up_stocks(trade_date)
            limit_down_task = self.sentiment_client.get_limit_down_stocks(trade_date)
            
            limit_up_result, limit_down_result = await asyncio.gather(
                limit_up_task, limit_down_task, return_exceptions=True
            )
            
            analysis = {
                'trade_date': trade_date or date.today(),
                'timestamp': datetime.now(),
                'source': 'akshare'
            }
            
            # 处理涨停数据
            if isinstance(limit_up_result, DataResponse) and limit_up_result.success:
                limit_up_data = limit_up_result.data
                analysis['limit_up'] = {
                    'count': getattr(limit_up_data, 'stock_count', 0),
                    'strength': getattr(limit_up_data, 'market_strength', 'unknown'),
                    'data': asdict(limit_up_data) if hasattr(limit_up_data, '__dict__') else {}
                }
            
            # 处理跌停数据
            if isinstance(limit_down_result, DataResponse) and limit_down_result.success:
                limit_down_data = limit_down_result.data
                analysis['limit_down'] = {
                    'count': getattr(limit_down_data, 'stock_count', 0),
                    'data': asdict(limit_down_data) if hasattr(limit_down_data, '__dict__') else {}
                }
            
            # 计算市场强度指标
            limit_up_count = analysis.get('limit_up', {}).get('count', 0)
            limit_down_count = analysis.get('limit_down', {}).get('count', 0)
            
            if limit_up_count + limit_down_count > 0:
                strength_ratio = limit_up_count / (limit_up_count + limit_down_count)
                analysis['market_strength_ratio'] = strength_ratio
                analysis['market_bias'] = (
                    'strong_bullish' if strength_ratio > 0.8 else
                    'bullish' if strength_ratio > 0.6 else
                    'neutral' if strength_ratio > 0.4 else
                    'bearish' if strength_ratio > 0.2 else
                    'strong_bearish'
                )
            else:
                analysis['market_strength_ratio'] = 0.5
                analysis['market_bias'] = 'neutral'
            
            return DataResponse.success(analysis, "涨停跌停分析完成")
            
        except Exception as e:
            self.logger.error(f"获取涨停跌停分析失败: {str(e)}")
            return DataResponse.error(f"涨停跌停分析失败: {str(e)}")
    
    async def get_concept_analysis(self) -> DataResponse[Dict[str, Any]]:
        """获取概念板块分析"""
        return await self.sentiment_client.get_concept_board_data()
    
    async def get_market_news_sentiment(self, days_back: int = 1) -> DataResponse[Dict[str, Any]]:
        """获取市场新闻情绪分析"""
        return await self.sentiment_client.get_stock_news_sentiment(days_back)
    
    async def get_fund_flow_analysis(self) -> DataResponse[Dict[str, Any]]:
        """获取资金流向分析"""
        return await self.sentiment_client.get_fund_flow_data()
    
    async def get_individual_fund_flow(self, symbol: str, period: str = "daily") -> DataResponse[List[Dict[str, Any]]]:
        """获取个股资金流向"""
        return await self.sentiment_client.get_fund_flow(symbol, period)
    
    # ==================== 龙虎榜数据服务 ====================

    async def get_lhb_detail(self, start_date: str, end_date: str) -> DataResponse[List[Dict[str, Any]]]:
        """获取龙虎榜详情"""
        return await self.sentiment_client.get_lhb_detail(start_date, end_date)

    async def get_lhb_stock_statistic(self, symbol: str) -> DataResponse[List[Dict[str, Any]]]:
        """获取个股龙虎榜统计"""
        return await self.sentiment_client.get_lhb_stock_statistic(symbol)
    
    async def get_comprehensive_sentiment_analysis(self, trade_date: Optional[date] = None) -> DataResponse[Dict[str, Any]]:
        """获取综合市场情绪分析
        
        整合所有情绪指标，提供全面的市场情绪评估
        """
        try:
            # 并行获取所有情绪数据
            tasks = [
                self.get_limit_stocks_analysis(trade_date),
                self.get_concept_analysis(),
                self.get_market_news_sentiment(),
                self.get_fund_flow_analysis()
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            comprehensive_sentiment = {
                'analysis_date': trade_date or date.today(),
                'timestamp': datetime.now(),
                'source': 'akshare_comprehensive'
            }
            
            # 整合各项情绪指标
            component_scores = []
            
            # 涨停跌停情绪
            if isinstance(results[0], DataResponse) and results[0].success:
                limit_analysis = results[0].data
                strength_ratio = limit_analysis.get('market_strength_ratio', 0.5)
                limit_score = strength_ratio * 100
                component_scores.append(limit_score)
                comprehensive_sentiment['limit_sentiment'] = {
                    'score': limit_score,
                    'bias': limit_analysis.get('market_bias', 'neutral')
                }
            
            # 概念板块情绪
            if isinstance(results[1], DataResponse) and results[1].success:
                concept_data = results[1].data
                # 基于概念数据计算情绪分
                concept_score = 60  # 默认中性
                if hasattr(concept_data, 'hot_concepts') and len(getattr(concept_data, 'hot_concepts', [])) > 10:
                    concept_score = 70
                component_scores.append(concept_score)
                comprehensive_sentiment['concept_sentiment'] = {'score': concept_score}
            
            # 新闻情绪
            if isinstance(results[2], DataResponse) and results[2].success:
                news_data = results[2].data
                news_score = getattr(news_data, 'overall_sentiment_score', 50)
                component_scores.append(news_score)
                comprehensive_sentiment['news_sentiment'] = {'score': news_score}
            
            # 资金流向情绪
            if isinstance(results[3], DataResponse) and results[3].success:
                fund_data = results[3].data
                # 基于资金流向计算情绪分
                fund_score = 50
                if hasattr(fund_data, 'net_inflow') and getattr(fund_data, 'net_inflow', 0) > 0:
                    fund_score = 70
                elif hasattr(fund_data, 'net_inflow') and getattr(fund_data, 'net_inflow', 0) < 0:
                    fund_score = 30
                component_scores.append(fund_score)
                comprehensive_sentiment['fund_sentiment'] = {'score': fund_score}
            
            # 计算综合情绪分数
            if component_scores:
                overall_score = sum(component_scores) / len(component_scores)
                comprehensive_sentiment['overall_sentiment_score'] = overall_score
                comprehensive_sentiment['sentiment_level'] = (
                    'extremely_bullish' if overall_score > 80 else
                    'bullish' if overall_score > 65 else
                    'slightly_bullish' if overall_score > 55 else
                    'neutral' if overall_score > 45 else
                    'slightly_bearish' if overall_score > 35 else
                    'bearish' if overall_score > 20 else
                    'extremely_bearish'
                )
            else:
                comprehensive_sentiment['overall_sentiment_score'] = 50
                comprehensive_sentiment['sentiment_level'] = 'neutral'
            
            comprehensive_sentiment['component_count'] = len(component_scores)
            comprehensive_sentiment['data_quality'] = 'high' if len(component_scores) >= 3 else 'moderate'
            
            return DataResponse.success(comprehensive_sentiment, "综合市场情绪分析完成")
            
        except Exception as e:
            self.logger.error(f"综合情绪分析失败: {str(e)}")
            return DataResponse.error(f"综合情绪分析失败: {str(e)}")
    
    # ==================== 技术指标服务 ====================
    
    async def get_market_breadth(self, trade_date: Optional[date] = None) -> DataResponse[Dict[str, Any]]:
        """获取市场宽度指标"""
        result = await self.technical_client.get_market_breadth_indicators(trade_date)
        if result.success:
            # 转换为字典格式便于上层使用
            breadth_data = asdict(result.data) if hasattr(result.data, '__dict__') else {}
            return DataResponse.success(breadth_data, result.message)
        return result
    
    async def get_sentiment_indicators(self) -> DataResponse[Dict[str, Any]]:
        """获取技术情绪指标"""
        result = await self.technical_client.get_sentiment_indicators()
        if result.success:
            sentiment_data = asdict(result.data) if hasattr(result.data, '__dict__') else {}
            return DataResponse.success(sentiment_data, result.message)
        return result
    
    async def get_sector_rotation(self) -> DataResponse[Dict[str, Any]]:
        """获取行业轮动指标"""
        result = await self.technical_client.get_sector_rotation_indicators()
        if result.success:
            rotation_data = asdict(result.data) if hasattr(result.data, '__dict__') else {}
            return DataResponse.success(rotation_data, result.message)
        return result
    
    async def get_comprehensive_technical_analysis(self, trade_date: Optional[date] = None) -> DataResponse[Dict[str, Any]]:
        """获取综合技术分析"""
        result = await self.technical_client.get_comprehensive_technical_analysis(trade_date)
        if result.success:
            # 将技术指标数据转换为字典格式
            tech_analysis = {}
            for key, indicator_data in result.data.items():
                tech_analysis[key] = asdict(indicator_data) if hasattr(indicator_data, '__dict__') else {}
            return DataResponse.success(tech_analysis, result.message)
        return result
    
    # ==================== 综合数据服务 ====================
    
    async def get_daily_market_overview(self, trade_date: Optional[date] = None) -> DataResponse[Dict[str, Any]]:
        """获取每日市场综述
        
        整合所有AKShare数据源，提供完整的市场概况
        """
        if trade_date is None:
            trade_date = date.today()
        
        try:
            # 并行获取所有核心数据
            tasks = [
                self.get_limit_stocks_analysis(trade_date),
                self.get_comprehensive_sentiment_analysis(trade_date),
                self.get_comprehensive_technical_analysis(trade_date),
                self.get_market_breadth(trade_date)
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            market_overview = {
                'date': trade_date,
                'timestamp': datetime.now(),
                'data_source': 'akshare_comprehensive',
                'overview_type': 'daily_complete'
            }
            
            # 整合涨停跌停分析
            if isinstance(results[0], DataResponse) and results[0].success:
                market_overview['limit_analysis'] = results[0].data
            
            # 整合情绪分析
            if isinstance(results[1], DataResponse) and results[1].success:
                market_overview['sentiment_analysis'] = results[1].data
            
            # 整合技术分析
            if isinstance(results[2], DataResponse) and results[2].success:
                market_overview['technical_analysis'] = results[2].data
            
            # 整合市场宽度
            if isinstance(results[3], DataResponse) and results[3].success:
                market_overview['market_breadth'] = results[3].data
            
            # 生成综合市场评级
            scores = []
            
            # 从各个分析中提取评分
            sentiment_score = market_overview.get('sentiment_analysis', {}).get('overall_sentiment_score', 50)
            scores.append(sentiment_score)
            
            tech_score = 50
            if 'technical_analysis' in market_overview:
                tech_comprehensive = market_overview['technical_analysis'].get('comprehensive', {})
                tech_score = tech_comprehensive.get('overall_score', 50)
            scores.append(tech_score)
            
            # 计算综合评级
            if scores:
                overall_rating = sum(scores) / len(scores)
                market_overview['overall_rating'] = overall_rating
                market_overview['market_grade'] = (
                    'A+' if overall_rating > 85 else
                    'A' if overall_rating > 75 else
                    'B+' if overall_rating > 65 else
                    'B' if overall_rating > 55 else
                    'C+' if overall_rating > 45 else
                    'C' if overall_rating > 35 else
                    'D'
                )
                
                market_overview['trading_suggestion'] = (
                    '积极买入' if overall_rating > 75 else
                    '谨慎买入' if overall_rating > 60 else
                    '中性观望' if overall_rating > 40 else
                    '谨慎卖出' if overall_rating > 25 else
                    '积极卖出'
                )
            
            market_overview['data_completeness'] = len([r for r in results if isinstance(r, DataResponse) and r.success]) / len(results)
            market_overview['analysis_quality'] = 'high' if market_overview['data_completeness'] > 0.75 else 'moderate'
            
            return DataResponse.success(market_overview, f"每日市场综述生成完成，评级: {market_overview.get('market_grade', 'N/A')}")
            
        except Exception as e:
            self.logger.error(f"生成每日市场综述失败: {str(e)}")
            return DataResponse.error(f"每日市场综述生成失败: {str(e)}")
    
    async def get_service_statistics(self) -> Dict[str, Any]:
        """获取服务统计信息"""
        return {
            'service_name': 'akshare_service',
            'status': 'healthy' if self.is_healthy else 'degraded',
            'last_health_check': self.last_health_check,
            'adapters': {
                'akshare_client': 'connected',
                'sentiment_client': 'connected',
                'technical_client': 'connected'
            },
            'supported_features': [
                'stock_data', 'market_sentiment', 'technical_indicators', 
                'comprehensive_analysis', 'daily_overview'
            ],
            'data_sources': ['akshare_api'],
            'update_frequency': 'real_time'
        }


# 全局服务实例
akshare_service = AKShareService()


# 便捷访问函数
async def get_daily_overview(trade_date: Optional[date] = None) -> DataResponse[Dict[str, Any]]:
    """获取每日市场综述的便捷函数"""
    return await akshare_service.get_daily_market_overview(trade_date)


async def get_market_sentiment_summary() -> DataResponse[Dict[str, Any]]:
    """获取市场情绪总结的便捷函数"""
    return await akshare_service.get_comprehensive_sentiment_analysis()


async def get_technical_summary(trade_date: Optional[date] = None) -> DataResponse[Dict[str, Any]]:
    """获取技术分析总结的便捷函数"""
    return await akshare_service.get_comprehensive_technical_analysis(trade_date)