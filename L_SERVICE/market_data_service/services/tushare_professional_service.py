"""
File Version: v1.0
Created Date: 2025-08-31
Last Modified: 2025-08-31
Author: Phase 3专业服务团队
Purpose: Tushare专业数据服务 - 服务层集成
Dependencies: tushare_professional_client、shared.models
Status: Implementation

Description:
    Phase 3服务层实施：整合Tushare专业数据客户端，为上层提供统一的业务级专业数据服务。
    基于用户2000积分配置优势，提供机构评级、回购、解禁、期权等专业数据分析。

Change History:
- v1.0 (2025-08-31): Phase 3服务层实现，集成4个专业数据接口
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any, Union
from datetime import datetime, date, timedelta
from dataclasses import asdict

from shared.models.data_models import DataResponse, DataSource
from config.configuration_manager import get_service_config

# 导入适配器层专业客户端
from L_ADAPTER.data_adapters.tushare_adapter.services.tushare_professional_client import (
    TushareProfessionalClient, get_tushare_professional_client
)


class TushareProfessionalService:
    """Tushare专业数据服务
    
    服务层业务逻辑处理，整合专业数据客户端，提供：
    - 投资决策支持服务
    - 股权结构分析服务  
    - 衍生品信息服务
    - 综合专业分析服务
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.config = get_service_config('tushare_professional_service')
        
        # 获取Tushare配置
        self.token = self.config.get('tushare_token', '')
        if not self.token:
            self.logger.warning("未配置Tushare Token，专业服务将无法使用")
        
        # 初始化专业客户端
        self.professional_client = None
        if self.token:
            self.professional_client = get_tushare_professional_client(self.token)
        
        # 服务状态
        self.is_healthy = False
        self.last_health_check = datetime.now()
        
        self.logger.info("Tushare专业数据服务初始化完成")
    
    async def initialize(self) -> bool:
        """初始化专业数据服务"""
        try:
            if not self.professional_client:
                self.logger.error("专业数据客户端未初始化")
                return False
            
            # 初始化客户端
            success = await self.professional_client.initialize()
            self.is_healthy = success
            
            if success:
                self.logger.info("✅ Tushare专业数据服务初始化成功")
            else:
                self.logger.error("❌ Tushare专业数据服务初始化失败")
            
            return success
            
        except Exception as e:
            self.logger.error(f"专业数据服务初始化异常: {str(e)}")
            self.is_healthy = False
            return False
    
    async def health_check(self) -> Dict[str, Any]:
        """服务健康检查"""
        try:
            health_status = {
                'service': 'tushare_professional_service',
                'status': 'healthy' if self.is_healthy else 'unhealthy',
                'timestamp': datetime.now(),
                'client_status': 'available' if self.professional_client else 'unavailable',
                'token_configured': bool(self.token),
                'last_check': self.last_health_check
            }
            
            # 如果客户端可用，测试连接
            if self.professional_client and self.is_healthy:
                try:
                    # 简单的连接测试
                    test_result = await self.professional_client.get_service_statistics()
                    health_status['api_test'] = 'passed' if test_result else 'failed'
                except Exception as e:
                    health_status['api_test'] = f'failed: {str(e)}'
                    self.is_healthy = False
                    health_status['status'] = 'degraded'
            
            self.last_health_check = datetime.now()
            return health_status
            
        except Exception as e:
            self.logger.error(f"健康检查失败: {str(e)}")
            return {
                'service': 'tushare_professional_service',
                'status': 'unhealthy',
                'error': str(e),
                'timestamp': datetime.now()
            }
    
    # ==================== 投资决策支持服务 ====================
    
    async def get_investment_analysis(self, symbol: str) -> DataResponse[Dict[str, Any]]:
        """获取投资分析报告
        
        整合机构评级和专业数据，生成投资决策支持报告
        """
        if not self.is_healthy:
            return DataResponse.error("专业数据服务不可用")
        
        try:
            # 获取专业数据概览
            overview_result = await self.professional_client.get_professional_data_overview(symbol)
            
            if not overview_result.success:
                return overview_result
            
            overview_data = overview_result.data
            
            # 增强分析逻辑
            investment_analysis = {
                'symbol': symbol,
                'analysis_date': datetime.now(),
                'analysis_type': 'comprehensive_investment',
                'data_source': 'tushare_pro_2000_enhanced'
            }
            
            # 基础数据整合
            investment_analysis.update(overview_data)
            
            # 增强投资建议生成
            enhanced_score = overview_data.get('investment_analysis', {}).get('investment_score', 50)
            risk_factors = overview_data.get('investment_analysis', {}).get('risk_factors', [])
            opportunity_factors = overview_data.get('investment_analysis', {}).get('opportunity_factors', [])
            
            # 基于数据完整性调整评分
            data_completeness = overview_data.get('data_completeness', 0)
            if data_completeness < 0.5:
                enhanced_score *= 0.9  # 数据不完整时降低评分可信度
                risk_factors.append("数据覆盖不完整")
            
            # 生成详细投资建议
            investment_recommendation = {
                'overall_score': round(enhanced_score, 1),
                'confidence_level': 'high' if data_completeness > 0.8 else 'medium' if data_completeness > 0.5 else 'low',
                'investment_horizon': 'medium_term',  # 基于数据特性建议中期投资
                'risk_level': 'moderate' if 30 < enhanced_score < 70 else 'high' if enhanced_score <= 30 else 'low',
                'position_suggestion': (
                    'overweight' if enhanced_score > 75 else
                    'normal' if enhanced_score > 60 else
                    'underweight' if enhanced_score > 40 else
                    'avoid'
                ),
                'key_monitoring_points': self._generate_monitoring_points(overview_data),
                'risk_factors': risk_factors,
                'opportunity_factors': opportunity_factors
            }
            
            investment_analysis['enhanced_investment_recommendation'] = investment_recommendation
            
            return DataResponse.success(
                data=investment_analysis,
                message=f"{symbol}投资分析完成，综合评分{enhanced_score:.1f}/100，建议{investment_recommendation['position_suggestion']}"
            )
            
        except Exception as e:
            self.logger.error(f"投资分析失败: {str(e)}")
            return DataResponse.error(f"投资分析失败: {str(e)}")
    
    def _generate_monitoring_points(self, overview_data: Dict[str, Any]) -> List[str]:
        """生成关键监控要点"""
        monitoring_points = []
        
        # 基于机构评级
        if 'institutional_ratings' in overview_data:
            ratings_info = overview_data['institutional_ratings']
            if ratings_info['total_ratings'] > 0:
                monitoring_points.append(f"关注{ratings_info['total_ratings']}家机构的评级变化")
                if ratings_info['avg_target_price'] > 0:
                    monitoring_points.append(f"目标价位{ratings_info['avg_target_price']:.2f}元")
        
        # 基于回购情况
        if 'stock_repurchases' in overview_data:
            repurchase_info = overview_data['stock_repurchases']
            if repurchase_info['repurchase_count'] > 0:
                monitoring_points.append(f"跟踪{repurchase_info['repurchase_count']}个回购方案的执行进度")
        
        # 基于解禁情况
        if 'share_float_schedule' in overview_data:
            float_info = overview_data['share_float_schedule']
            if float_info['major_float_count'] > 0:
                monitoring_points.append(f"警惕{float_info['major_float_count']}次重大解禁对股价的冲击")
        
        return monitoring_points
    
    async def get_institutional_ratings_analysis(self, 
                                               symbol: str,
                                               days_back: int = 30) -> DataResponse[Dict[str, Any]]:
        """获取机构评级深度分析"""
        if not self.is_healthy:
            return DataResponse.error("专业数据服务不可用")
        
        try:
            start_date = (datetime.now() - timedelta(days=days_back)).strftime('%Y%m%d')
            
            ratings_result = await self.professional_client.get_institutional_ratings(
                symbol, start_date
            )
            
            if not ratings_result.success:
                return ratings_result
            
            # 增强分析
            ratings_data = ratings_result.data
            enhanced_analysis = {
                'symbol': symbol,
                'analysis_period': days_back,
                'raw_data': ratings_data,
                'enhanced_insights': {}
            }
            
            # 评级趋势分析
            ratings_list = ratings_data.get('ratings', [])
            if ratings_list:
                # 按时间排序分析趋势
                sorted_ratings = sorted(ratings_list, key=lambda x: x['research_date'])
                
                # 评级变化趋势
                rating_changes = [r for r in sorted_ratings if r['rating_change']]
                upgrade_count = len([r for r in rating_changes if '上调' in str(r['rating_change'])])
                downgrade_count = len([r for r in rating_changes if '下调' in str(r['rating_change'])])
                
                # 目标价分析
                target_prices = [r['target_price'] for r in sorted_ratings if r['target_price']]
                price_trend = None
                if len(target_prices) >= 2:
                    recent_avg = sum(target_prices[-3:]) / len(target_prices[-3:])
                    earlier_avg = sum(target_prices[:3]) / len(target_prices[:3])
                    price_trend = 'rising' if recent_avg > earlier_avg else 'falling'
                
                enhanced_analysis['enhanced_insights'] = {
                    'rating_trend': {
                        'upgrade_count': upgrade_count,
                        'downgrade_count': downgrade_count,
                        'net_trend': 'positive' if upgrade_count > downgrade_count else 'negative' if downgrade_count > upgrade_count else 'neutral'
                    },
                    'target_price_trend': price_trend,
                    'coverage_intensity': len(set([r['institution'] for r in ratings_list])),
                    'recent_activity': len([r for r in sorted_ratings if r['research_date'] >= (datetime.now() - timedelta(days=7)).strftime('%Y%m%d')])
                }
            
            return DataResponse.success(
                data=enhanced_analysis,
                message=f"{symbol}机构评级深度分析完成，{days_back}天内{len(ratings_list)}条评级"
            )
            
        except Exception as e:
            self.logger.error(f"机构评级分析失败: {str(e)}")
            return DataResponse.error(f"机构评级分析失败: {str(e)}")
    
    # ==================== 股权结构分析服务 ====================
    
    async def get_equity_structure_analysis(self, symbol: str) -> DataResponse[Dict[str, Any]]:
        """获取股权结构分析
        
        基于回购和解禁数据，分析股权结构变化趋势
        """
        if not self.is_healthy:
            return DataResponse.error("专业数据服务不可用")
        
        try:
            # 并行获取回购和解禁数据
            repurchase_task = self.professional_client.get_stock_repurchases(symbol)
            float_task = self.professional_client.get_share_float_schedule(symbol)
            
            repurchase_result, float_result = await asyncio.gather(
                repurchase_task, float_task, return_exceptions=True
            )
            
            equity_analysis = {
                'symbol': symbol,
                'analysis_date': datetime.now(),
                'analysis_type': 'equity_structure',
                'data_quality': 'high'
            }
            
            # 回购影响分析
            if isinstance(repurchase_result, DataResponse) and repurchase_result.success:
                repurchase_data = repurchase_result.data
                equity_analysis['repurchase_impact'] = {
                    'total_repurchase_amount': repurchase_data.get('total_amount', 0),
                    'total_repurchase_volume': repurchase_data.get('total_volume', 0),
                    'repurchase_frequency': repurchase_data.get('total_count', 0),
                    'market_impact': 'positive' if repurchase_data.get('total_amount', 0) > 10000 else 'neutral'  # 1亿元以上为显著正面
                }
            
            # 解禁压力分析
            if isinstance(float_result, DataResponse) and float_result.success:
                float_data = float_result.data
                major_floats = float_data.get('near_term_major_floats', [])
                
                # 计算解禁压力等级
                total_float_ratio = sum([f['float_ratio'] for f in major_floats])
                pressure_level = (
                    'high' if total_float_ratio > 10 else
                    'medium' if total_float_ratio > 5 else
                    'low'
                )
                
                equity_analysis['float_pressure'] = {
                    'major_float_count': len(major_floats),
                    'total_float_ratio': round(total_float_ratio, 2),
                    'pressure_level': pressure_level,
                    'key_float_dates': [f['float_date'] for f in major_floats[:3]]
                }
            
            # 综合股权结构评估
            structure_score = 70  # 基准分
            
            # 回购加分
            if 'repurchase_impact' in equity_analysis:
                if equity_analysis['repurchase_impact']['market_impact'] == 'positive':
                    structure_score += 15
            
            # 解禁减分
            if 'float_pressure' in equity_analysis:
                pressure = equity_analysis['float_pressure']['pressure_level']
                if pressure == 'high':
                    structure_score -= 20
                elif pressure == 'medium':
                    structure_score -= 10
            
            equity_analysis['structure_assessment'] = {
                'structure_score': max(0, min(100, structure_score)),
                'stability_level': 'stable' if structure_score > 60 else 'unstable',
                'key_risks': self._identify_structure_risks(equity_analysis),
                'investment_implications': self._generate_structure_implications(structure_score)
            }
            
            return DataResponse.success(
                data=equity_analysis,
                message=f"{symbol}股权结构分析完成，稳定性评分{structure_score}/100"
            )
            
        except Exception as e:
            self.logger.error(f"股权结构分析失败: {str(e)}")
            return DataResponse.error(f"股权结构分析失败: {str(e)}")
    
    def _identify_structure_risks(self, equity_data: Dict[str, Any]) -> List[str]:
        """识别股权结构风险"""
        risks = []
        
        if 'float_pressure' in equity_data:
            pressure_info = equity_data['float_pressure']
            if pressure_info['pressure_level'] == 'high':
                risks.append(f"近期有{pressure_info['major_float_count']}次重大解禁，解禁比例{pressure_info['total_float_ratio']:.1f}%")
        
        if 'repurchase_impact' in equity_data:
            repurchase_info = equity_data['repurchase_impact']
            if repurchase_info['repurchase_frequency'] == 0:
                risks.append("缺乏股份回购支撑，股价缺少催化剂")
        
        return risks
    
    def _generate_structure_implications(self, score: float) -> List[str]:
        """生成股权结构投资含义"""
        implications = []
        
        if score > 80:
            implications.append("股权结构稳定，适合中长期持有")
        elif score > 60:
            implications.append("股权结构总体稳定，需关注解禁时点")
        elif score > 40:
            implications.append("股权结构存在不稳定因素，建议谨慎")
        else:
            implications.append("股权结构不稳定，建议规避")
        
        return implications
    
    # ==================== 衍生品信息服务 ====================
    
    async def get_options_market_analysis(self, exchange: str = 'SSE') -> DataResponse[Dict[str, Any]]:
        """获取期权市场分析"""
        if not self.is_healthy:
            return DataResponse.error("专业数据服务不可用")
        
        try:
            # 获取期权基本信息
            options_result = await self.professional_client.get_options_basic_info(exchange)
            
            if not options_result.success:
                return options_result
            
            options_data = options_result.data
            
            # 期权市场分析
            market_analysis = {
                'exchange': exchange,
                'analysis_date': datetime.now(),
                'raw_data': options_data,
                'market_insights': {}
            }
            
            # 市场活跃度分析
            total_options = options_data.get('total_count', 0)
            type_distribution = options_data.get('type_distribution', {})
            underlying_stats = options_data.get('underlying_stats', {})
            expiring_soon = options_data.get('expiring_soon_count', 0)
            
            # 看涨看跌比例分析
            call_count = type_distribution.get('C', 0)
            put_count = type_distribution.get('P', 0)
            call_put_ratio = call_count / put_count if put_count > 0 else float('inf')
            
            # 标的集中度分析
            if underlying_stats:
                top_underlying = max(underlying_stats.values(), key=lambda x: x['total_count'])
                concentration = top_underlying['total_count'] / total_options if total_options > 0 else 0
            else:
                concentration = 0
            
            market_analysis['market_insights'] = {
                'market_scale': {
                    'total_contracts': total_options,
                    'scale_level': 'large' if total_options > 1000 else 'medium' if total_options > 500 else 'small'
                },
                'structure_analysis': {
                    'call_put_ratio': round(call_put_ratio, 2) if call_put_ratio != float('inf') else 'N/A',
                    'market_sentiment': 'bullish' if call_put_ratio > 1.2 else 'bearish' if call_put_ratio < 0.8 else 'neutral',
                    'concentration_level': 'high' if concentration > 0.5 else 'medium' if concentration > 0.3 else 'low'
                },
                'trading_opportunities': {
                    'expiring_soon_count': expiring_soon,
                    'arbitrage_potential': 'high' if expiring_soon > total_options * 0.1 else 'low',
                    'volatility_trading': 'active' if len(underlying_stats) > 10 else 'limited'
                }
            }
            
            return DataResponse.success(
                data=market_analysis,
                message=f"{exchange}期权市场分析完成，共{total_options}个合约，看涨看跌比{call_put_ratio:.2f}" if call_put_ratio != float('inf') else f"{exchange}期权市场分析完成，共{total_options}个合约"
            )
            
        except Exception as e:
            self.logger.error(f"期权市场分析失败: {str(e)}")
            return DataResponse.error(f"期权市场分析失败: {str(e)}")
    
    # ==================== 综合专业分析服务 ====================
    
    async def get_comprehensive_professional_analysis(self, 
                                                    symbol: str,
                                                    include_options: bool = False) -> DataResponse[Dict[str, Any]]:
        """获取综合专业分析报告
        
        整合所有专业数据源，生成全面的投资分析报告
        """
        if not self.is_healthy:
            return DataResponse.error("专业数据服务不可用")
        
        try:
            # 并行获取专业分析
            investment_task = self.get_investment_analysis(symbol)
            equity_task = self.get_equity_structure_analysis(symbol)
            ratings_task = self.get_institutional_ratings_analysis(symbol)
            
            tasks = [investment_task, equity_task, ratings_task]
            if include_options:
                options_task = self.get_options_market_analysis()
                tasks.append(options_task)
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            comprehensive_report = {
                'symbol': symbol,
                'report_date': datetime.now(),
                'report_type': 'comprehensive_professional_analysis',
                'data_source': 'tushare_pro_2000_full',
                'analysis_modules': []
            }
            
            # 整合各模块分析结果
            analysis_scores = []
            
            # 投资分析
            if isinstance(results[0], DataResponse) and results[0].success:
                investment_data = results[0].data
                comprehensive_report['investment_analysis'] = investment_data
                if 'enhanced_investment_recommendation' in investment_data:
                    analysis_scores.append(investment_data['enhanced_investment_recommendation']['overall_score'])
                comprehensive_report['analysis_modules'].append('investment_analysis')
            
            # 股权结构分析
            if isinstance(results[1], DataResponse) and results[1].success:
                equity_data = results[1].data
                comprehensive_report['equity_structure_analysis'] = equity_data
                if 'structure_assessment' in equity_data:
                    analysis_scores.append(equity_data['structure_assessment']['structure_score'])
                comprehensive_report['analysis_modules'].append('equity_structure_analysis')
            
            # 机构评级分析
            if isinstance(results[2], DataResponse) and results[2].success:
                ratings_data = results[2].data
                comprehensive_report['institutional_ratings_analysis'] = ratings_data
                comprehensive_report['analysis_modules'].append('institutional_ratings_analysis')
            
            # 期权分析（如果包含）
            if include_options and len(results) > 3:
                if isinstance(results[3], DataResponse) and results[3].success:
                    options_data = results[3].data
                    comprehensive_report['options_market_analysis'] = options_data
                    comprehensive_report['analysis_modules'].append('options_market_analysis')
            
            # 生成综合评级和建议
            if analysis_scores:
                overall_score = sum(analysis_scores) / len(analysis_scores)
                comprehensive_report['comprehensive_rating'] = {
                    'overall_score': round(overall_score, 1),
                    'rating_grade': (
                        'A+' if overall_score > 90 else
                        'A' if overall_score > 80 else
                        'B+' if overall_score > 70 else
                        'B' if overall_score > 60 else
                        'C+' if overall_score > 50 else
                        'C' if overall_score > 40 else
                        'D'
                    ),
                    'confidence_level': 'high' if len(comprehensive_report['analysis_modules']) >= 3 else 'medium',
                    'investment_recommendation': (
                        'strong_buy' if overall_score > 85 else
                        'buy' if overall_score > 70 else
                        'hold' if overall_score > 50 else
                        'sell' if overall_score > 30 else
                        'strong_sell'
                    )
                }
            
            comprehensive_report['report_completeness'] = len(comprehensive_report['analysis_modules']) / (4 if include_options else 3)
            
            return DataResponse.success(
                data=comprehensive_report,
                message=f"{symbol}综合专业分析完成，评级{comprehensive_report.get('comprehensive_rating', {}).get('rating_grade', 'N/A')}，{len(comprehensive_report['analysis_modules'])}个模块"
            )
            
        except Exception as e:
            self.logger.error(f"综合专业分析失败: {str(e)}")
            return DataResponse.error(f"综合专业分析失败: {str(e)}")
    
    async def get_service_statistics(self) -> Dict[str, Any]:
        """获取专业数据服务统计信息"""
        try:
            client_stats = {}
            if self.professional_client:
                client_stats = await self.professional_client.get_service_statistics()
            
            return {
                'service_name': 'tushare_professional_service',
                'service_status': 'healthy' if self.is_healthy else 'unhealthy',
                'client_statistics': client_stats,
                'supported_analysis': [
                    'investment_analysis',
                    'institutional_ratings_analysis', 
                    'equity_structure_analysis',
                    'options_market_analysis',
                    'comprehensive_professional_analysis'
                ],
                'data_sources': ['tushare_pro_2000'],
                'target_users': 'professional_investors',
                'service_level': 'premium'
            }
        except Exception as e:
            return {'error': str(e)}


# 全局服务实例
tushare_professional_service = TushareProfessionalService()


# 便捷访问函数
async def get_investment_analysis(symbol: str) -> DataResponse[Dict[str, Any]]:
    """获取投资分析的便捷函数"""
    if not tushare_professional_service.is_healthy:
        await tushare_professional_service.initialize()
    return await tushare_professional_service.get_investment_analysis(symbol)


async def get_comprehensive_analysis(symbol: str, include_options: bool = False) -> DataResponse[Dict[str, Any]]:
    """获取综合专业分析的便捷函数"""
    if not tushare_professional_service.is_healthy:
        await tushare_professional_service.initialize()
    return await tushare_professional_service.get_comprehensive_professional_analysis(symbol, include_options)