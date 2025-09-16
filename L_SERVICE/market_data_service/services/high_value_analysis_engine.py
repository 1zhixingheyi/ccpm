"""
File Version: v1.0
Created Date: 2025-08-31
Last Modified: 2025-08-31
Author: Phase 4-5双重实施团队
Purpose: 高价值分析引擎 - Phase 5核心功能
Dependencies: tushare_professional_service、qmt_realtime_client、pandas
Status: Implementation

Description:
    Phase 5高价值分析数据引擎，整合专业数据和实时数据，提供：
    - 智能投资决策支持分析
    - 多维度风险评估模型
    - 实时市场机会识别
    - 基于AI的交易信号生成

Change History:
- v1.0 (2025-08-31): Phase 5初始版本，高价值分析引擎核心实现
"""

import asyncio
import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum

from shared.models.data_models import DataResponse, DataSource
from config.configuration_manager import get_service_config

# 导入专业数据服务
from L_SERVICE.market_data_service.services.tushare_professional_service import (
    tushare_professional_service
)

# 导入QMT实时客户端
from L_ADAPTER.broker_adapters.qmt_adapter.qmt_realtime_client import (
    get_qmt_realtime_client
)


class AnalysisLevel(Enum):
    """分析级别枚举"""
    BASIC = "basic"
    STANDARD = "standard" 
    PROFESSIONAL = "professional"
    EXPERT = "expert"


class MarketTrend(Enum):
    """市场趋势枚举"""
    STRONG_BULLISH = "strong_bullish"
    BULLISH = "bullish"
    NEUTRAL = "neutral"
    BEARISH = "bearish"
    STRONG_BEARISH = "strong_bearish"


@dataclass
class InvestmentSignal:
    """投资信号数据类"""
    signal_type: str
    strength: float  # 0-100
    confidence: float  # 0-100
    recommendation: str
    reasoning: List[str]
    risk_level: str
    time_horizon: str
    expected_return: Optional[float] = None
    max_drawdown: Optional[float] = None


@dataclass
class MarketOpportunity:
    """市场机会数据类"""
    symbol: str
    opportunity_type: str
    score: float
    description: str
    entry_price: float
    target_price: float
    stop_loss: float
    time_frame: str
    risk_reward_ratio: float


class HighValueAnalysisEngine:
    """高价值分析引擎
    
    Phase 5核心分析引擎，提供：
    - 基于Tushare 2000积分专业数据的深度分析
    - 结合QMT实时数据的智能决策支持
    - 多维度风险评估和机会识别
    - AI驱动的投资信号生成
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.config = get_service_config('high_value_analysis_engine')
        
        # 获取配置
        self.qmt_account_id = self.config.get('qmt_account_id', '8886163456')
        self.analysis_cache_ttl = self.config.get('analysis_cache_ttl', 300)  # 5分钟缓存
        
        # 初始化客户端
        self.qmt_client = get_qmt_realtime_client(self.qmt_account_id)
        
        # 分析缓存
        self.analysis_cache = {}  # {symbol_level: (timestamp, analysis_result)}
        
        # 分析模型配置
        self.analysis_weights = {
            'professional_score': 0.4,  # 专业数据权重40%
            'technical_score': 0.3,     # 技术分析权重30%
            'momentum_score': 0.2,      # 动量分析权重20%
            'sentiment_score': 0.1      # 市场情绪权重10%
        }
        
        # 风险模型参数
        self.risk_params = {
            'max_position_size': 0.1,     # 最大单只股票仓位10%
            'sector_concentration': 0.3,   # 行业集中度限制30%
            'volatility_threshold': 0.25,  # 波动率阈值25%
            'correlation_threshold': 0.7   # 相关性阈值0.7
        }
        
        # 服务状态
        self.is_healthy = False
        self.last_health_check = datetime.now()
        
        self.logger.info("高价值分析引擎初始化完成")
    
    async def initialize(self) -> bool:
        """初始化高价值分析引擎"""
        try:
            # 初始化QMT客户端
            qmt_success = await self.qmt_client.initialize()
            
            # 初始化专业数据服务
            prof_success = await tushare_professional_service.initialize()
            
            self.is_healthy = qmt_success and prof_success
            
            if self.is_healthy:
                self.logger.info("✅ 高价值分析引擎初始化成功")
            else:
                self.logger.error("❌ 高价值分析引擎初始化失败")
            
            return self.is_healthy
            
        except Exception as e:
            self.logger.error(f"高价值分析引擎初始化异常: {str(e)}")
            self.is_healthy = False
            return False
    
    async def health_check(self) -> Dict[str, Any]:
        """服务健康检查"""
        try:
            health_status = {
                'service': 'high_value_analysis_engine',
                'status': 'healthy' if self.is_healthy else 'unhealthy',
                'timestamp': datetime.now(),
                'qmt_client_status': 'available' if self.qmt_client else 'unavailable',
                'professional_service_status': 'available' if tushare_professional_service else 'unavailable',
                'cache_size': len(self.analysis_cache),
                'last_check': self.last_health_check
            }
            
            # 测试各服务连接
            if self.qmt_client and self.is_healthy:
                try:
                    qmt_stats = await self.qmt_client.get_service_statistics()
                    health_status['qmt_test'] = 'passed' if qmt_stats else 'failed'
                except Exception as e:
                    health_status['qmt_test'] = f'failed: {str(e)}'
            
            if tushare_professional_service and tushare_professional_service.is_healthy:
                try:
                    prof_stats = await tushare_professional_service.get_service_statistics()
                    health_status['professional_test'] = 'passed' if prof_stats else 'failed'
                except Exception as e:
                    health_status['professional_test'] = f'failed: {str(e)}'
            
            self.last_health_check = datetime.now()
            return health_status
            
        except Exception as e:
            self.logger.error(f"健康检查失败: {str(e)}")
            return {
                'service': 'high_value_analysis_engine',
                'status': 'unhealthy',
                'error': str(e),
                'timestamp': datetime.now()
            }
    
    # ==================== 综合投资分析 ====================
    
    async def get_comprehensive_investment_analysis(self,
                                                  symbol: str,
                                                  analysis_level: AnalysisLevel = AnalysisLevel.STANDARD) -> DataResponse[Dict[str, Any]]:
        """获取综合投资分析
        
        Args:
            symbol: 股票代码
            analysis_level: 分析级别
            
        Returns:
            综合投资分析结果
        """
        if not self.is_healthy:
            return DataResponse.error("高价值分析引擎不可用")
        
        try:
            cache_key = f"{symbol}_{analysis_level.value}"
            
            # 检查缓存
            if cache_key in self.analysis_cache:
                cache_time, cached_data = self.analysis_cache[cache_key]
                if (datetime.now() - cache_time).seconds < self.analysis_cache_ttl:
                    return DataResponse.success(
                        data=cached_data,
                        message=f"从缓存获取{symbol}综合投资分析"
                    )
            
            analysis_result = {
                'symbol': symbol,
                'analysis_level': analysis_level.value,
                'analysis_time': datetime.now(),
                'data_sources': ['tushare_pro_2000', 'qmt_realtime']
            }
            
            # 1. 专业数据分析 (基于Tushare 2000积分)
            professional_analysis = await self._get_professional_data_analysis(symbol)
            analysis_result['professional_analysis'] = professional_analysis
            
            # 2. 技术分析 (基于QMT实时数据)
            technical_analysis = await self._get_technical_analysis(symbol, analysis_level)
            analysis_result['technical_analysis'] = technical_analysis
            
            # 3. 动量分析
            if analysis_level in [AnalysisLevel.STANDARD, AnalysisLevel.PROFESSIONAL, AnalysisLevel.EXPERT]:
                momentum_analysis = await self._get_momentum_analysis(symbol)
                analysis_result['momentum_analysis'] = momentum_analysis
            
            # 4. 高级分析 (专业级和专家级)
            if analysis_level in [AnalysisLevel.PROFESSIONAL, AnalysisLevel.EXPERT]:
                # 市场情绪分析
                sentiment_analysis = await self._get_market_sentiment_analysis(symbol)
                analysis_result['sentiment_analysis'] = sentiment_analysis
                
                # 相关性分析
                correlation_analysis = await self._get_correlation_analysis(symbol)
                analysis_result['correlation_analysis'] = correlation_analysis
            
            # 5. 专家级分析
            if analysis_level == AnalysisLevel.EXPERT:
                # AI预测模型
                ai_prediction = await self._get_ai_prediction_analysis(symbol)
                analysis_result['ai_prediction'] = ai_prediction
                
                # 风险场景分析
                risk_scenarios = await self._get_risk_scenario_analysis(symbol)
                analysis_result['risk_scenarios'] = risk_scenarios
            
            # 6. 综合评分和建议生成
            comprehensive_score = await self._calculate_comprehensive_score(analysis_result)
            investment_signals = await self._generate_investment_signals(analysis_result, comprehensive_score)
            
            analysis_result['comprehensive_assessment'] = {
                'overall_score': comprehensive_score,
                'investment_grade': self._score_to_grade(comprehensive_score),
                'investment_signals': [asdict(signal) for signal in investment_signals],
                'risk_assessment': await self._assess_investment_risks(analysis_result),
                'portfolio_impact': await self._assess_portfolio_impact(symbol, comprehensive_score)
            }
            
            # 更新缓存
            self.analysis_cache[cache_key] = (datetime.now(), analysis_result)
            
            return DataResponse.success(
                data=analysis_result,
                message=f"{symbol}综合投资分析完成，评分{comprehensive_score:.1f}/100"
            )
            
        except Exception as e:
            self.logger.error(f"综合投资分析失败: {str(e)}")
            return DataResponse.error(f"综合投资分析失败: {str(e)}")
    
    async def _get_professional_data_analysis(self, symbol: str) -> Dict[str, Any]:
        """获取专业数据分析"""
        try:
            # 获取综合专业分析
            prof_result = await tushare_professional_service.get_comprehensive_professional_analysis(symbol, True)
            
            if prof_result.success:
                prof_data = prof_result.data
                
                return {
                    'data_source': 'tushare_pro_2000',
                    'comprehensive_rating': prof_data.get('comprehensive_rating', {}),
                    'investment_analysis': prof_data.get('investment_analysis', {}),
                    'institutional_ratings': prof_data.get('institutional_ratings_analysis', {}),
                    'equity_structure': prof_data.get('equity_structure_analysis', {}),
                    'options_market': prof_data.get('options_market_analysis', {}),
                    'data_completeness': prof_data.get('report_completeness', 0),
                    'analysis_status': 'success'
                }
            else:
                return {
                    'analysis_status': 'failed',
                    'error': prof_result.message,
                    'fallback_score': 50  # 默认中性评分
                }
                
        except Exception as e:
            self.logger.warning(f"专业数据分析异常: {str(e)}")
            return {'analysis_status': 'error', 'error': str(e)}
    
    async def _get_technical_analysis(self, symbol: str, level: AnalysisLevel) -> Dict[str, Any]:
        """获取技术分析"""
        try:
            # 获取多周期实时K线数据
            periods = ['1m', '5m', '15m', '30m', '1h'] if level == AnalysisLevel.EXPERT else ['5m', '15m', '1h']
            
            technical_data = {}
            for period in periods:
                klines_result = await self.qmt_client.get_realtime_klines(symbol, period, 100)
                if klines_result.success and not klines_result.data.empty:
                    df = klines_result.data
                    
                    # 计算技术指标
                    indicators = self._calculate_technical_indicators(df)
                    technical_data[period] = {
                        'indicators': indicators,
                        'trend_analysis': self._analyze_trend(df),
                        'support_resistance': self._identify_support_resistance(df)
                    }
            
            # 综合技术分析评分
            tech_score = self._calculate_technical_score(technical_data)
            
            return {
                'data_source': 'qmt_realtime',
                'technical_indicators': technical_data,
                'technical_score': tech_score,
                'trend_consistency': self._analyze_trend_consistency(technical_data),
                'breakout_signals': self._identify_breakout_signals(technical_data),
                'analysis_status': 'success'
            }
            
        except Exception as e:
            self.logger.warning(f"技术分析异常: {str(e)}")
            return {'analysis_status': 'error', 'error': str(e)}
    
    async def _get_momentum_analysis(self, symbol: str) -> Dict[str, Any]:
        """获取动量分析"""
        try:
            # 获取实时行情
            quotes_result = await self.qmt_client.get_realtime_quotes([symbol])
            if not quotes_result.success:
                return {'analysis_status': 'failed', 'error': 'unable to get quotes'}
            
            current_quote = quotes_result.data[symbol]
            
            # 获取短期K线数据计算动量
            klines_result = await self.qmt_client.get_realtime_klines(symbol, '1m', 60)
            if not klines_result.success:
                return {'analysis_status': 'failed', 'error': 'unable to get klines'}
            
            df = klines_result.data
            
            # 价格动量
            price_momentum = self._calculate_price_momentum(df)
            
            # 成交量动量
            volume_momentum = self._calculate_volume_momentum(df)
            
            # 波动率分析
            volatility_analysis = self._analyze_volatility(df)
            
            # 动量综合评分
            momentum_score = (price_momentum * 0.5 + volume_momentum * 0.3 + volatility_analysis['score'] * 0.2)
            
            return {
                'price_momentum': price_momentum,
                'volume_momentum': volume_momentum,
                'volatility_analysis': volatility_analysis,
                'momentum_score': round(momentum_score, 1),
                'momentum_grade': self._score_to_momentum_grade(momentum_score),
                'analysis_status': 'success'
            }
            
        except Exception as e:
            self.logger.warning(f"动量分析异常: {str(e)}")
            return {'analysis_status': 'error', 'error': str(e)}
    
    async def _get_market_sentiment_analysis(self, symbol: str) -> Dict[str, Any]:
        """获取市场情绪分析"""
        try:
            sentiment_data = {
                'data_source': 'composite',
                'sentiment_indicators': {}
            }
            
            # 基于专业数据的情绪指标
            try:
                prof_result = await tushare_professional_service.get_institutional_ratings_analysis(symbol)
                if prof_result.success:
                    ratings_data = prof_result.data
                    enhanced_insights = ratings_data.get('enhanced_insights', {})
                    
                    sentiment_data['sentiment_indicators']['institutional_sentiment'] = {
                        'rating_trend': enhanced_insights.get('rating_trend', {}),
                        'coverage_intensity': enhanced_insights.get('coverage_intensity', 0),
                        'recent_activity': enhanced_insights.get('recent_activity', 0)
                    }
            except:
                pass
            
            # 基于技术指标的情绪分析
            klines_result = await self.qmt_client.get_realtime_klines(symbol, '5m', 50)
            if klines_result.success:
                df = klines_result.data
                
                # 计算情绪相关指标
                sentiment_data['sentiment_indicators']['technical_sentiment'] = {
                    'rsi_sentiment': 'bullish' if df['rsi'].iloc[-1] > 50 else 'bearish',
                    'volume_sentiment': 'strong' if df['volume_ratio'].iloc[-1] > 1.5 else 'weak',
                    'trend_sentiment': 'positive' if df['close'].iloc[-1] > df['ma20'].iloc[-1] else 'negative'
                }
            
            # 综合情绪评分
            sentiment_score = self._calculate_sentiment_score(sentiment_data['sentiment_indicators'])
            sentiment_data['overall_sentiment'] = {
                'score': sentiment_score,
                'grade': self._score_to_sentiment_grade(sentiment_score),
                'market_mood': self._interpret_market_mood(sentiment_score)
            }
            
            return sentiment_data
            
        except Exception as e:
            self.logger.warning(f"市场情绪分析异常: {str(e)}")
            return {'analysis_status': 'error', 'error': str(e)}
    
    async def _get_correlation_analysis(self, symbol: str) -> Dict[str, Any]:
        """获取相关性分析"""
        try:
            # 获取相关股票列表 (同行业或相关概念)
            related_symbols = await self._get_related_symbols(symbol)
            
            correlation_data = {
                'target_symbol': symbol,
                'related_symbols': related_symbols[:10],  # 最多10只相关股票
                'correlations': {}
            }
            
            if related_symbols:
                # 获取相关股票的价格数据
                all_symbols = [symbol] + related_symbols[:10]
                price_data = {}
                
                for sym in all_symbols:
                    klines_result = await self.qmt_client.get_realtime_klines(sym, '15m', 100)
                    if klines_result.success and not klines_result.data.empty:
                        price_data[sym] = klines_result.data['close'].values
                
                # 计算相关性矩阵
                if len(price_data) > 1:
                    correlation_matrix = self._calculate_correlation_matrix(price_data)
                    correlation_data['correlations'] = correlation_matrix
                    
                    # 分析相关性强度
                    target_correlations = correlation_matrix.get(symbol, {})
                    high_corr_symbols = [sym for sym, corr in target_correlations.items() 
                                       if abs(corr) > 0.7 and sym != symbol]
                    
                    correlation_data['analysis'] = {
                        'high_correlation_count': len(high_corr_symbols),
                        'high_correlation_symbols': high_corr_symbols,
                        'avg_correlation': np.mean(list(target_correlations.values())) if target_correlations else 0,
                        'correlation_risk': 'high' if len(high_corr_symbols) > 3 else 'moderate' if len(high_corr_symbols) > 1 else 'low'
                    }
            
            return correlation_data
            
        except Exception as e:
            self.logger.warning(f"相关性分析异常: {str(e)}")
            return {'analysis_status': 'error', 'error': str(e)}
    
    async def _get_ai_prediction_analysis(self, symbol: str) -> Dict[str, Any]:
        """获取AI预测分析"""
        try:
            # 获取历史数据用于预测
            klines_result = await self.qmt_client.get_realtime_klines(symbol, '1h', 200)
            if not klines_result.success:
                return {'analysis_status': 'failed', 'error': 'insufficient data'}
            
            df = klines_result.data
            
            # 简化的AI预测模型 (基于历史模式识别)
            prediction_data = {
                'prediction_horizon': '5_days',
                'model_type': 'pattern_recognition',
                'confidence_level': 'medium'
            }
            
            # 识别价格模式
            patterns = self._identify_price_patterns(df)
            prediction_data['identified_patterns'] = patterns
            
            # 基于模式的价格预测
            current_price = df['close'].iloc[-1]
            
            # 简单的趋势预测
            recent_trend = (df['close'].iloc[-10:].mean() - df['close'].iloc[-20:-10].mean()) / df['close'].iloc[-20:-10].mean()
            predicted_change = recent_trend * 0.5  # 保守预测
            
            prediction_data['price_prediction'] = {
                'current_price': float(current_price),
                'predicted_price_5d': float(current_price * (1 + predicted_change)),
                'predicted_change_pct': round(predicted_change * 100, 2),
                'confidence': min(80, max(40, 60 + abs(recent_trend) * 1000))  # 40-80%置信度
            }
            
            # 支撑阻力预测
            support_levels = self._predict_support_levels(df)
            resistance_levels = self._predict_resistance_levels(df)
            
            prediction_data['key_levels'] = {
                'support_levels': support_levels,
                'resistance_levels': resistance_levels,
                'breakout_probability': self._calculate_breakout_probability(df, resistance_levels)
            }
            
            return prediction_data
            
        except Exception as e:
            self.logger.warning(f"AI预测分析异常: {str(e)}")
            return {'analysis_status': 'error', 'error': str(e)}
    
    async def _get_risk_scenario_analysis(self, symbol: str) -> Dict[str, Any]:
        """获取风险场景分析"""
        try:
            # 获取价格和成交量数据
            klines_result = await self.qmt_client.get_realtime_klines(symbol, '1d', 100)
            if not klines_result.success:
                return {'analysis_status': 'failed', 'error': 'insufficient data'}
            
            df = klines_result.data
            
            risk_scenarios = {
                'analysis_date': datetime.now(),
                'scenarios': {}
            }
            
            # 历史波动率分析
            returns = df['close'].pct_change().dropna()
            volatility = returns.std() * np.sqrt(252)  # 年化波动率
            
            # VaR计算 (Value at Risk)
            var_95 = np.percentile(returns, 5)
            var_99 = np.percentile(returns, 1)
            
            # 最大回撤分析
            cumulative_returns = (1 + returns).cumprod()
            max_drawdown = (cumulative_returns / cumulative_returns.cummax() - 1).min()
            
            risk_scenarios['risk_metrics'] = {
                'annual_volatility': round(volatility * 100, 2),
                'var_95_1day': round(var_95 * 100, 2),
                'var_99_1day': round(var_99 * 100, 2),
                'max_drawdown': round(max_drawdown * 100, 2),
                'sharpe_ratio': round(returns.mean() / returns.std() * np.sqrt(252), 2) if returns.std() > 0 else 0
            }
            
            # 压力测试场景
            current_price = df['close'].iloc[-1]
            
            stress_scenarios = {
                'market_crash_10': {
                    'scenario': '市场下跌10%',
                    'expected_price': current_price * 0.9,
                    'probability': '5%',
                    'impact': 'high'
                },
                'sector_rotation': {
                    'scenario': '行业轮动',
                    'expected_price': current_price * 0.95,
                    'probability': '15%',
                    'impact': 'medium'
                },
                'liquidity_crisis': {
                    'scenario': '流动性危机',
                    'expected_price': current_price * 0.85,
                    'probability': '3%',
                    'impact': 'very_high'
                }
            }
            
            risk_scenarios['stress_tests'] = stress_scenarios
            
            # 风险等级评估
            risk_level = self._assess_overall_risk_level(risk_scenarios['risk_metrics'])
            risk_scenarios['overall_risk_assessment'] = {
                'risk_level': risk_level,
                'risk_score': self._calculate_risk_score(risk_scenarios['risk_metrics']),
                'recommended_position_size': self._calculate_recommended_position_size(risk_level)
            }
            
            return risk_scenarios
            
        except Exception as e:
            self.logger.warning(f"风险场景分析异常: {str(e)}")
            return {'analysis_status': 'error', 'error': str(e)}
    
    # ==================== 市场机会识别 ====================
    
    async def identify_market_opportunities(self,
                                          symbols: List[str],
                                          opportunity_types: List[str] = None) -> DataResponse[List[MarketOpportunity]]:
        """识别市场投资机会
        
        Args:
            symbols: 股票代码列表
            opportunity_types: 机会类型过滤
            
        Returns:
            市场机会列表
        """
        if not self.is_healthy:
            return DataResponse.error("高价值分析引擎不可用")
        
        try:
            if not opportunity_types:
                opportunity_types = ['breakout', 'reversal', 'momentum', 'value']
            
            opportunities = []
            
            for symbol in symbols[:20]:  # 限制最多20只股票
                try:
                    symbol_opportunities = await self._identify_symbol_opportunities(symbol, opportunity_types)
                    opportunities.extend(symbol_opportunities)
                except Exception as e:
                    self.logger.warning(f"识别{symbol}机会失败: {str(e)}")
                    continue
            
            # 按评分排序
            opportunities.sort(key=lambda x: x.score, reverse=True)
            
            return DataResponse.success(
                data=opportunities[:50],  # 返回前50个机会
                message=f"识别到{len(opportunities)}个投资机会"
            )
            
        except Exception as e:
            self.logger.error(f"市场机会识别失败: {str(e)}")
            return DataResponse.error(f"市场机会识别失败: {str(e)}")
    
    async def _identify_symbol_opportunities(self, symbol: str, opportunity_types: List[str]) -> List[MarketOpportunity]:
        """识别单个股票的投资机会"""
        opportunities = []
        
        try:
            # 获取实时数据和技术分析
            klines_result = await self.qmt_client.get_realtime_klines(symbol, '15m', 100)
            if not klines_result.success:
                return opportunities
            
            df = klines_result.data
            current_price = df['close'].iloc[-1]
            
            # 突破机会识别
            if 'breakout' in opportunity_types:
                breakout_opp = self._identify_breakout_opportunity(symbol, df, current_price)
                if breakout_opp:
                    opportunities.append(breakout_opp)
            
            # 反转机会识别
            if 'reversal' in opportunity_types:
                reversal_opp = self._identify_reversal_opportunity(symbol, df, current_price)
                if reversal_opp:
                    opportunities.append(reversal_opp)
            
            # 动量机会识别
            if 'momentum' in opportunity_types:
                momentum_opp = self._identify_momentum_opportunity(symbol, df, current_price)
                if momentum_opp:
                    opportunities.append(momentum_opp)
            
            # 价值机会识别 (需要专业数据)
            if 'value' in opportunity_types:
                value_opp = await self._identify_value_opportunity(symbol, current_price)
                if value_opp:
                    opportunities.append(value_opp)
            
        except Exception as e:
            self.logger.warning(f"识别{symbol}机会异常: {str(e)}")
        
        return opportunities
    
    # ==================== 辅助计算方法 ====================
    
    def _calculate_technical_indicators(self, df: pd.DataFrame) -> Dict[str, Any]:
        """计算技术指标"""
        try:
            indicators = {}
            
            # 移动平均线
            indicators['ma5'] = df['close'].rolling(window=5).mean().iloc[-1]
            indicators['ma10'] = df['close'].rolling(window=10).mean().iloc[-1]
            indicators['ma20'] = df['close'].rolling(window=20).mean().iloc[-1]
            
            # RSI
            delta = df['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            indicators['rsi'] = (100 - (100 / (1 + rs))).iloc[-1]
            
            # MACD
            exp1 = df['close'].ewm(span=12).mean()
            exp2 = df['close'].ewm(span=26).mean()
            macd_line = exp1 - exp2
            signal_line = macd_line.ewm(span=9).mean()
            indicators['macd'] = macd_line.iloc[-1]
            indicators['macd_signal'] = signal_line.iloc[-1]
            indicators['macd_histogram'] = (macd_line - signal_line).iloc[-1]
            
            # 布林带
            bb_mid = df['close'].rolling(window=20).mean()
            bb_std = df['close'].rolling(window=20).std()
            indicators['bb_upper'] = (bb_mid + (bb_std * 2)).iloc[-1]
            indicators['bb_lower'] = (bb_mid - (bb_std * 2)).iloc[-1]
            indicators['bb_width'] = ((indicators['bb_upper'] - indicators['bb_lower']) / bb_mid.iloc[-1] * 100)
            
            return indicators
            
        except Exception as e:
            self.logger.warning(f"技术指标计算失败: {str(e)}")
            return {}
    
    def _calculate_price_momentum(self, df: pd.DataFrame) -> float:
        """计算价格动量"""
        try:
            # 计算多期价格动量
            momentum_1h = (df['close'].iloc[-1] - df['close'].iloc[-12]) / df['close'].iloc[-12] * 100  # 1小时动量
            momentum_4h = (df['close'].iloc[-1] - df['close'].iloc[-48]) / df['close'].iloc[-48] * 100  # 4小时动量
            
            # 加权平均
            weighted_momentum = momentum_1h * 0.7 + momentum_4h * 0.3
            
            # 转换为0-100评分
            momentum_score = max(0, min(100, 50 + weighted_momentum * 5))
            
            return round(momentum_score, 1)
            
        except Exception as e:
            self.logger.warning(f"价格动量计算失败: {str(e)}")
            return 50.0
    
    def _calculate_volume_momentum(self, df: pd.DataFrame) -> float:
        """计算成交量动量"""
        try:
            # 近期成交量与历史平均比较
            recent_volume_avg = df['volume'].iloc[-10:].mean()
            historical_volume_avg = df['volume'].iloc[-50:-10].mean()
            
            volume_ratio = recent_volume_avg / historical_volume_avg if historical_volume_avg > 0 else 1
            
            # 转换为0-100评分
            volume_score = max(0, min(100, 30 + np.log(volume_ratio) * 20))
            
            return round(volume_score, 1)
            
        except Exception as e:
            self.logger.warning(f"成交量动量计算失败: {str(e)}")
            return 50.0
    
    def _analyze_volatility(self, df: pd.DataFrame) -> Dict[str, Any]:
        """分析波动率"""
        try:
            returns = df['close'].pct_change().dropna()
            volatility = returns.std()
            
            # 波动率评分 (低波动率高分)
            volatility_score = max(0, min(100, 100 - volatility * 1000))
            
            return {
                'volatility': round(volatility, 4),
                'volatility_percentile': round(volatility_score, 1),
                'score': volatility_score,
                'risk_level': 'low' if volatility < 0.02 else 'medium' if volatility < 0.05 else 'high'
            }
            
        except Exception as e:
            self.logger.warning(f"波动率分析失败: {str(e)}")
            return {'score': 50.0, 'risk_level': 'medium'}
    
    async def _calculate_comprehensive_score(self, analysis_result: Dict[str, Any]) -> float:
        """计算综合评分"""
        try:
            scores = {}
            
            # 专业数据评分
            if 'professional_analysis' in analysis_result:
                prof_data = analysis_result['professional_analysis']
                if prof_data.get('analysis_status') == 'success':
                    comprehensive_rating = prof_data.get('comprehensive_rating', {})
                    scores['professional_score'] = comprehensive_rating.get('overall_score', 50)
                else:
                    scores['professional_score'] = prof_data.get('fallback_score', 50)
            
            # 技术分析评分
            if 'technical_analysis' in analysis_result:
                tech_data = analysis_result['technical_analysis']
                if tech_data.get('analysis_status') == 'success':
                    scores['technical_score'] = tech_data.get('technical_score', 50)
                else:
                    scores['technical_score'] = 50
            
            # 动量评分
            if 'momentum_analysis' in analysis_result:
                momentum_data = analysis_result['momentum_analysis']
                if momentum_data.get('analysis_status') == 'success':
                    scores['momentum_score'] = momentum_data.get('momentum_score', 50)
                else:
                    scores['momentum_score'] = 50
            
            # 情绪评分
            if 'sentiment_analysis' in analysis_result:
                sentiment_data = analysis_result['sentiment_analysis']
                if 'overall_sentiment' in sentiment_data:
                    scores['sentiment_score'] = sentiment_data['overall_sentiment'].get('score', 50)
                else:
                    scores['sentiment_score'] = 50
            
            # 加权计算综合评分
            weighted_score = 0
            total_weight = 0
            
            for score_type, score_value in scores.items():
                weight = self.analysis_weights.get(score_type, 0.1)
                weighted_score += score_value * weight
                total_weight += weight
            
            # 归一化
            if total_weight > 0:
                final_score = weighted_score / total_weight
            else:
                final_score = 50
            
            return max(0, min(100, round(final_score, 1)))
            
        except Exception as e:
            self.logger.warning(f"综合评分计算失败: {str(e)}")
            return 50.0
    
    async def _generate_investment_signals(self, analysis_result: Dict[str, Any], overall_score: float) -> List[InvestmentSignal]:
        """生成投资信号"""
        signals = []
        
        try:
            # 主要投资信号
            if overall_score > 75:
                signals.append(InvestmentSignal(
                    signal_type="strong_buy",
                    strength=min(100, overall_score + 10),
                    confidence=85,
                    recommendation="强烈买入",
                    reasoning=["综合评分优秀", "多项指标积极"],
                    risk_level="medium",
                    time_horizon="medium_term",
                    expected_return=15.0
                ))
            elif overall_score > 60:
                signals.append(InvestmentSignal(
                    signal_type="buy",
                    strength=overall_score,
                    confidence=70,
                    recommendation="买入",
                    reasoning=["综合评分良好"],
                    risk_level="medium",
                    time_horizon="medium_term"
                ))
            elif overall_score > 40:
                signals.append(InvestmentSignal(
                    signal_type="hold",
                    strength=overall_score,
                    confidence=60,
                    recommendation="持有观望",
                    reasoning=["评分中性"],
                    risk_level="medium",
                    time_horizon="short_term"
                ))
            else:
                signals.append(InvestmentSignal(
                    signal_type="sell",
                    strength=100 - overall_score,
                    confidence=70,
                    recommendation="卖出",
                    reasoning=["综合评分偏低"],
                    risk_level="high",
                    time_horizon="short_term"
                ))
            
            # 基于技术分析的短期信号
            if 'technical_analysis' in analysis_result:
                tech_data = analysis_result['technical_analysis']
                if tech_data.get('breakout_signals'):
                    signals.append(InvestmentSignal(
                        signal_type="breakout",
                        strength=70,
                        confidence=65,
                        recommendation="关注突破",
                        reasoning=["检测到潜在突破信号"],
                        risk_level="medium",
                        time_horizon="short_term"
                    ))
            
            return signals
            
        except Exception as e:
            self.logger.warning(f"投资信号生成失败: {str(e)}")
            return []
    
    def _score_to_grade(self, score: float) -> str:
        """评分转等级"""
        if score >= 90:
            return 'A+'
        elif score >= 80:
            return 'A'
        elif score >= 70:
            return 'B+'
        elif score >= 60:
            return 'B'
        elif score >= 50:
            return 'C+'
        elif score >= 40:
            return 'C'
        else:
            return 'D'
    
    async def get_service_statistics(self) -> Dict[str, Any]:
        """获取服务统计信息"""
        try:
            qmt_stats = {}
            if self.qmt_client:
                qmt_stats = await self.qmt_client.get_service_statistics()
            
            prof_stats = {}
            if tushare_professional_service:
                prof_stats = await tushare_professional_service.get_service_statistics()
            
            return {
                'service_name': 'high_value_analysis_engine',
                'service_status': 'healthy' if self.is_healthy else 'unhealthy',
                'qmt_client_statistics': qmt_stats,
                'professional_service_statistics': prof_stats,
                'analysis_cache_size': len(self.analysis_cache),
                'supported_analysis_levels': [level.value for level in AnalysisLevel],
                'supported_opportunity_types': ['breakout', 'reversal', 'momentum', 'value'],
                'analysis_weights': self.analysis_weights,
                'risk_parameters': self.risk_params,
                'service_level': 'expert'
            }
        except Exception as e:
            return {'error': str(e)}


# 全局服务实例
high_value_analysis_engine = HighValueAnalysisEngine()


# 便捷访问函数
async def get_comprehensive_analysis(symbol: str, level: AnalysisLevel = AnalysisLevel.STANDARD) -> DataResponse[Dict[str, Any]]:
    """获取综合分析的便捷函数"""
    if not high_value_analysis_engine.is_healthy:
        await high_value_analysis_engine.initialize()
    return await high_value_analysis_engine.get_comprehensive_investment_analysis(symbol, level)


async def identify_opportunities(symbols: List[str], types: List[str] = None) -> DataResponse[List[MarketOpportunity]]:
    """识别投资机会的便捷函数"""
    if not high_value_analysis_engine.is_healthy:
        await high_value_analysis_engine.initialize()
    return await high_value_analysis_engine.identify_market_opportunities(symbols, types)