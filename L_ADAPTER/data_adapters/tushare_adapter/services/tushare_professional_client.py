"""
File Version: v1.0
Created Date: 2025-08-31
Last Modified: 2025-08-31
Author: Phase 3专业数据扩展团队
Purpose: Tushare专业数据客户端 - 基于2000积分独占优势
Dependencies: tushare、pandas、asyncio、shared.models
Status: Implementation

Description:
    Phase 3实施：基于用户Tushare 2000积分配置，实现4个专业独占数据接口：
    - 机构评级数据 (stk_surv) - 2000积分专享
    - 股票回购数据 (repurchase) - 2000积分专享  
    - 限售股解禁 (share_float) - 2000积分专享
    - 期权基本信息 (opt_basic) - 2000积分专享

Change History:
- v1.0 (2025-08-31): Phase 3初始版本，实现4个专业独占接口
"""

import asyncio
import logging
from datetime import datetime, date, timedelta
from typing import Any, Dict, List, Optional, Union
from decimal import Decimal
from concurrent.futures import ThreadPoolExecutor
import pandas as pd

try:
    import tushare as ts
    TUSHARE_AVAILABLE = True
except ImportError:
    TUSHARE_AVAILABLE = False
    ts = None

from shared.models.data_models import DataResponse, DataSource
from shared.models.market_models import DataSource


class TushareProfessionalClient:
    """Tushare专业数据客户端 - Phase 3实施
    
    基于用户2000积分独占优势，提供专业级金融数据服务：
    - 投资决策支持：机构评级、股票回购
    - 股权结构分析：限售股解禁  
    - 衍生品交易：期权基本信息
    """
    
    def __init__(self, token: str):
        """初始化Tushare专业数据客户端
        
        Args:
            token: Tushare Pro API Token (需要2000积分)
        """
        self.logger = logging.getLogger(__name__)
        self.token = token
        self.pro_api = None
        self.data_source = DataSource.TUSHARE
        self.executor = ThreadPoolExecutor(max_workers=4)
        
        # 2000积分配置参数
        self.daily_quota_limit = 2000
        self.professional_apis_enabled = True
        
        self.logger.info("Tushare专业数据客户端初始化 - 2000积分配置")
    
    async def initialize(self) -> bool:
        """初始化专业数据客户端"""
        if not TUSHARE_AVAILABLE:
            self.logger.error("Tushare库未安装")
            return False
        
        try:
            ts.set_token(self.token)
            self.pro_api = ts.pro_api()
            
            # 验证2000积分权限
            test_result = await self._run_sync_in_executor(
                self.pro_api.trade_cal,
                exchange='SSE',
                start_date='20240801',
                end_date='20240801'
            )
            
            if test_result is not None and not test_result.empty:
                self.logger.info("✅ Tushare 2000积分专业客户端连接成功")
                return True
            else:
                self.logger.error("❌ Tushare连接验证失败")
                return False
                
        except Exception as e:
            self.logger.error(f"❌ Tushare专业客户端初始化失败: {str(e)}")
            return False
    
    async def _run_sync_in_executor(self, func, *args, **kwargs):
        """在线程池中运行同步函数"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(self.executor, lambda: func(*args, **kwargs))
    
    # ==================== 机构评级数据接口 ====================
    
    async def get_institutional_ratings(self, 
                                       symbol: str,
                                       start_date: Optional[str] = None,
                                       end_date: Optional[str] = None) -> DataResponse[Dict[str, Any]]:
        """获取机构评级数据 (stk_surv) - 2000积分专享
        
        提供券商研报评级、目标价等投资决策关键数据
        
        Args:
            symbol: 股票代码 (如: 000001.SZ)
            start_date: 开始日期 (YYYYMMDD)
            end_date: 结束日期 (YYYYMMDD)
            
        Returns:
            包含机构评级数据的响应
        """
        try:
            # 默认获取最近30天数据
            if not end_date:
                end_date = datetime.now().strftime('%Y%m%d')
            if not start_date:
                start_date = (datetime.now() - timedelta(days=30)).strftime('%Y%m%d')
            
            # 调用Tushare stk_surv接口 (需要2000积分)
            ratings_data = await self._run_sync_in_executor(
                self.pro_api.stk_surv,
                ts_code=symbol,
                start_date=start_date,
                end_date=end_date
            )
            
            if ratings_data is None or ratings_data.empty:
                return DataResponse.success(
                    data={'symbol': symbol, 'ratings': [], 'total_count': 0},
                    message=f"未找到{symbol}的机构评级数据"
                )
            
            # 处理机构评级数据
            ratings_list = []
            for _, row in ratings_data.iterrows():
                rating_info = {
                    'symbol': row.get('ts_code', symbol),
                    'research_date': row.get('research_date', ''),
                    'institution': row.get('institution', ''),
                    'analyst': row.get('analyst', ''),
                    'rating': row.get('rating', ''),
                    'rating_change': row.get('rating_change', ''),
                    'target_price': float(row.get('target_price', 0)) if row.get('target_price') else None,
                    'last_price': float(row.get('last_price', 0)) if row.get('last_price') else None,
                    'upside_potential': 0.0  # 计算上升空间
                }
                
                # 计算上升空间
                if rating_info['target_price'] and rating_info['last_price'] and rating_info['last_price'] > 0:
                    rating_info['upside_potential'] = (
                        (rating_info['target_price'] - rating_info['last_price']) / rating_info['last_price'] * 100
                    )
                
                ratings_list.append(rating_info)
            
            # 统计分析
            total_count = len(ratings_list)
            avg_target_price = 0
            if ratings_list:
                target_prices = [r['target_price'] for r in ratings_list if r['target_price']]
                if target_prices:
                    avg_target_price = sum(target_prices) / len(target_prices)
            
            # 评级分布统计
            rating_distribution = {}
            for rating in ratings_list:
                rating_key = rating['rating']
                if rating_key:
                    rating_distribution[rating_key] = rating_distribution.get(rating_key, 0) + 1
            
            result_data = {
                'symbol': symbol,
                'query_period': f"{start_date} - {end_date}",
                'ratings': ratings_list,
                'total_count': total_count,
                'avg_target_price': round(avg_target_price, 2),
                'rating_distribution': rating_distribution,
                'data_source': 'tushare_pro_2000',
                'api_interface': 'stk_surv',
                'timestamp': datetime.now()
            }
            
            return DataResponse.success(
                data=result_data,
                message=f"获取{symbol}机构评级数据成功，共{total_count}条记录"
            )
            
        except Exception as e:
            self.logger.error(f"获取机构评级数据失败: {str(e)}")
            return DataResponse.error(f"机构评级数据获取失败: {str(e)}")
    
    # ==================== 股票回购数据接口 ====================
    
    async def get_stock_repurchases(self,
                                  symbol: Optional[str] = None,
                                  start_date: Optional[str] = None,
                                  end_date: Optional[str] = None) -> DataResponse[Dict[str, Any]]:
        """获取股票回购数据 (repurchase) - 2000积分专享
        
        提供上市公司回购方案、实施进度等关键信息
        
        Args:
            symbol: 股票代码 (可选，为空时获取全市场)
            start_date: 开始日期 (YYYYMMDD)
            end_date: 结束日期 (YYYYMMDD)
            
        Returns:
            包含股票回购数据的响应
        """
        try:
            # 默认获取最近90天数据
            if not end_date:
                end_date = datetime.now().strftime('%Y%m%d')
            if not start_date:
                start_date = (datetime.now() - timedelta(days=90)).strftime('%Y%m%d')
            
            # 调用Tushare repurchase接口 (需要2000积分)
            repurchase_params = {
                'start_date': start_date,
                'end_date': end_date
            }
            if symbol:
                repurchase_params['ts_code'] = symbol
            
            repurchase_data = await self._run_sync_in_executor(
                self.pro_api.repurchase,
                **repurchase_params
            )
            
            if repurchase_data is None or repurchase_data.empty:
                target = symbol if symbol else "全市场"
                return DataResponse.success(
                    data={'repurchases': [], 'total_count': 0},
                    message=f"未找到{target}的股票回购数据"
                )
            
            # 处理回购数据
            repurchases_list = []
            for _, row in repurchase_data.iterrows():
                repurchase_info = {
                    'symbol': row.get('ts_code', ''),
                    'company_name': row.get('name', ''),
                    'ann_date': row.get('ann_date', ''),  # 公告日期
                    'end_date': row.get('end_date', ''),  # 回购期限
                    'proc': row.get('proc', ''),  # 进展
                    'exp_date': row.get('exp_date', ''),  # 过期日期
                    'vol': float(row.get('vol', 0)) if row.get('vol') else 0,  # 回购数量(万股)
                    'amount': float(row.get('amount', 0)) if row.get('amount') else 0,  # 回购金额(万元)  
                    'high_limit': float(row.get('high_limit', 0)) if row.get('high_limit') else 0,  # 回购价格上限
                    'low_limit': float(row.get('low_limit', 0)) if row.get('low_limit') else 0,  # 回购价格下限
                    'purpose': row.get('purpose', ''),  # 回购用途
                    'way': row.get('way', ''),  # 回购方式
                }
                repurchases_list.append(repurchase_info)
            
            # 统计分析
            total_count = len(repurchases_list)
            total_amount = sum([r['amount'] for r in repurchases_list if r['amount']])
            total_volume = sum([r['vol'] for r in repurchases_list if r['vol']])
            
            # 按进展状态统计
            proc_distribution = {}
            for repurchase in repurchases_list:
                proc_key = repurchase['proc'] or '未知'
                proc_distribution[proc_key] = proc_distribution.get(proc_key, 0) + 1
            
            result_data = {
                'query_period': f"{start_date} - {end_date}",
                'repurchases': repurchases_list,
                'total_count': total_count,
                'total_amount': round(total_amount, 2),  # 万元
                'total_volume': round(total_volume, 2),  # 万股
                'proc_distribution': proc_distribution,
                'data_source': 'tushare_pro_2000',
                'api_interface': 'repurchase',
                'timestamp': datetime.now()
            }
            
            if symbol:
                result_data['symbol'] = symbol
            
            return DataResponse.success(
                data=result_data,
                message=f"获取股票回购数据成功，共{total_count}条记录，总金额{total_amount:.1f}万元"
            )
            
        except Exception as e:
            self.logger.error(f"获取股票回购数据失败: {str(e)}")
            return DataResponse.error(f"股票回购数据获取失败: {str(e)}")
    
    # ==================== 限售股解禁数据接口 ====================
    
    async def get_share_float_schedule(self,
                                     symbol: Optional[str] = None,
                                     start_date: Optional[str] = None,
                                     end_date: Optional[str] = None) -> DataResponse[Dict[str, Any]]:
        """获取限售股解禁数据 (share_float) - 2000积分专享
        
        提供限售股解禁时间表，影响供求关系和股价走势
        
        Args:
            symbol: 股票代码 (可选)
            start_date: 开始日期 (YYYYMMDD)
            end_date: 结束日期 (YYYYMMDD)
            
        Returns:
            包含限售股解禁数据的响应
        """
        try:
            # 默认获取未来180天的解禁数据
            if not start_date:
                start_date = datetime.now().strftime('%Y%m%d')
            if not end_date:
                end_date = (datetime.now() + timedelta(days=180)).strftime('%Y%m%d')
            
            # 调用Tushare share_float接口 (需要2000积分)
            float_params = {
                'start_date': start_date,
                'end_date': end_date
            }
            if symbol:
                float_params['ts_code'] = symbol
            
            float_data = await self._run_sync_in_executor(
                self.pro_api.share_float,
                **float_params
            )
            
            if float_data is None or float_data.empty:
                target = symbol if symbol else "全市场"
                return DataResponse.success(
                    data={'float_schedule': [], 'total_count': 0},
                    message=f"未找到{target}的限售股解禁数据"
                )
            
            # 处理解禁数据
            float_schedule = []
            for _, row in float_data.iterrows():
                float_info = {
                    'symbol': row.get('ts_code', ''),
                    'company_name': row.get('name', ''),
                    'float_date': row.get('float_date', ''),  # 解禁日期
                    'float_share': float(row.get('float_share', 0)) if row.get('float_share') else 0,  # 解禁股数(万股)
                    'float_ratio': float(row.get('float_ratio', 0)) if row.get('float_ratio') else 0,  # 解禁股数/总股本
                    'holder_name': row.get('holder_name', ''),  # 股东名称
                    'share_type': row.get('share_type', ''),  # 股份类型
                }
                float_schedule.append(float_info)
            
            # 按解禁日期排序
            float_schedule.sort(key=lambda x: x['float_date'])
            
            # 统计分析
            total_count = len(float_schedule)
            total_float_shares = sum([f['float_share'] for f in float_schedule if f['float_share']])
            
            # 按月份统计解禁规模
            monthly_stats = {}
            for float_item in float_schedule:
                date_str = float_item['float_date']
                if date_str and len(date_str) >= 6:
                    month_key = f"{date_str[:4]}-{date_str[4:6]}"
                    if month_key not in monthly_stats:
                        monthly_stats[month_key] = {
                            'count': 0,
                            'total_shares': 0
                        }
                    monthly_stats[month_key]['count'] += 1
                    monthly_stats[month_key]['total_shares'] += float_item['float_share']
            
            # 最近30天内的重大解禁(>1%)
            near_term_major_floats = []
            cutoff_date = (datetime.now() + timedelta(days=30)).strftime('%Y%m%d')
            for float_item in float_schedule:
                if (float_item['float_date'] >= start_date and 
                    float_item['float_date'] <= cutoff_date and
                    float_item['float_ratio'] > 1.0):  # 解禁比例>1%
                    near_term_major_floats.append(float_item)
            
            result_data = {
                'query_period': f"{start_date} - {end_date}",
                'float_schedule': float_schedule,
                'total_count': total_count,
                'total_float_shares': round(total_float_shares, 2),  # 万股
                'monthly_stats': monthly_stats,
                'near_term_major_floats': near_term_major_floats,
                'major_float_count': len(near_term_major_floats),
                'data_source': 'tushare_pro_2000',
                'api_interface': 'share_float',
                'timestamp': datetime.now()
            }
            
            if symbol:
                result_data['symbol'] = symbol
            
            return DataResponse.success(
                data=result_data,
                message=f"获取限售股解禁数据成功，共{total_count}条记录，近期重大解禁{len(near_term_major_floats)}条"
            )
            
        except Exception as e:
            self.logger.error(f"获取限售股解禁数据失败: {str(e)}")
            return DataResponse.error(f"限售股解禁数据获取失败: {str(e)}")
    
    # ==================== 期权基本信息接口 ====================
    
    async def get_options_basic_info(self,
                                   exchange: str = 'SSE',
                                   option_type: Optional[str] = None) -> DataResponse[Dict[str, Any]]:
        """获取期权基本信息 (opt_basic) - 2000积分专享
        
        提供期权合约基本信息，支持衍生品交易策略
        
        Args:
            exchange: 交易所代码 (SSE-上交所, SZSE-深交所, DCE-大商所, CZCE-郑商所, SHFE-上期所)
            option_type: 期权类型 (C-看涨, P-看跌)
            
        Returns:
            包含期权基本信息的响应
        """
        try:
            # 调用Tushare opt_basic接口 (需要2000积分)
            opt_params = {'exchange': exchange}
            if option_type:
                opt_params['opt_type'] = option_type
            
            options_data = await self._run_sync_in_executor(
                self.pro_api.opt_basic,
                **opt_params
            )
            
            if options_data is None or options_data.empty:
                return DataResponse.success(
                    data={'options': [], 'total_count': 0},
                    message=f"未找到{exchange}交易所的期权数据"
                )
            
            # 处理期权数据
            options_list = []
            for _, row in options_data.iterrows():
                option_info = {
                    'ts_code': row.get('ts_code', ''),  # 期权代码
                    'exchange': row.get('exchange', ''),  # 交易所
                    'name': row.get('name', ''),  # 期权名称
                    'per_unit': row.get('per_unit', ''),  # 合约单位
                    'opt_code': row.get('opt_code', ''),  # 期权代码
                    'opt_type': row.get('opt_type', ''),  # 期权类型
                    'exercise_type': row.get('exercise_type', ''),  # 行权方式
                    'exercise_price': float(row.get('exercise_price', 0)) if row.get('exercise_price') else 0,  # 行权价格
                    'underlying_code': row.get('underlying_code', ''),  # 标的代码
                    'underlying_name': row.get('underlying_name', ''),  # 标的名称
                    'list_date': row.get('list_date', ''),  # 上市日期
                    'delist_date': row.get('delist_date', ''),  # 摘牌日期
                    'last_edate': row.get('last_edate', ''),  # 最后行权日
                    'last_ddate': row.get('last_ddate', ''),  # 最后交易日
                    'quote_unit': row.get('quote_unit', ''),  # 报价单位
                    'min_price_chg': float(row.get('min_price_chg', 0)) if row.get('min_price_chg') else 0,  # 最小价格变动
                }
                options_list.append(option_info)
            
            # 统计分析
            total_count = len(options_list)
            
            # 按期权类型统计
            type_distribution = {}
            for option in options_list:
                opt_type = option['opt_type'] or '未知'
                type_distribution[opt_type] = type_distribution.get(opt_type, 0) + 1
            
            # 按标的统计
            underlying_stats = {}
            for option in options_list:
                underlying = option['underlying_code']
                if underlying:
                    if underlying not in underlying_stats:
                        underlying_stats[underlying] = {
                            'name': option['underlying_name'],
                            'call_count': 0,
                            'put_count': 0,
                            'total_count': 0
                        }
                    
                    underlying_stats[underlying]['total_count'] += 1
                    if option['opt_type'] == 'C':
                        underlying_stats[underlying]['call_count'] += 1
                    elif option['opt_type'] == 'P':
                        underlying_stats[underlying]['put_count'] += 1
            
            # 即将到期的期权 (30天内)
            expiring_soon = []
            cutoff_date = (datetime.now() + timedelta(days=30)).strftime('%Y%m%d')
            current_date = datetime.now().strftime('%Y%m%d')
            
            for option in options_list:
                if (option['last_ddate'] and 
                    option['last_ddate'] >= current_date and 
                    option['last_ddate'] <= cutoff_date):
                    expiring_soon.append(option)
            
            result_data = {
                'exchange': exchange,
                'option_type_filter': option_type,
                'options': options_list,
                'total_count': total_count,
                'type_distribution': type_distribution,
                'underlying_stats': underlying_stats,
                'expiring_soon': expiring_soon,
                'expiring_soon_count': len(expiring_soon),
                'data_source': 'tushare_pro_2000',
                'api_interface': 'opt_basic',
                'timestamp': datetime.now()
            }
            
            return DataResponse.success(
                data=result_data,
                message=f"获取{exchange}期权基本信息成功，共{total_count}个合约，近期到期{len(expiring_soon)}个"
            )
            
        except Exception as e:
            self.logger.error(f"获取期权基本信息失败: {str(e)}")
            return DataResponse.error(f"期权基本信息获取失败: {str(e)}")
    
    # ==================== 综合专业数据概览 ====================
    
    async def get_professional_data_overview(self, symbol: str) -> DataResponse[Dict[str, Any]]:
        """获取指定股票的专业数据概览
        
        整合4个专业接口的关键信息，提供投资决策支持
        
        Args:
            symbol: 股票代码
            
        Returns:
            包含专业数据概览的响应
        """
        try:
            # 并行获取4个专业数据接口
            ratings_task = self.get_institutional_ratings(symbol)
            repurchase_task = self.get_stock_repurchases(symbol)
            float_task = self.get_share_float_schedule(symbol)
            
            ratings_result, repurchase_result, float_result = await asyncio.gather(
                ratings_task,
                repurchase_task, 
                float_task,
                return_exceptions=True
            )
            
            overview = {
                'symbol': symbol,
                'analysis_time': datetime.now(),
                'data_source': 'tushare_pro_2000_comprehensive'
            }
            
            # 整合机构评级信息
            if isinstance(ratings_result, DataResponse) and ratings_result.success:
                ratings_data = ratings_result.data
                overview['institutional_ratings'] = {
                    'total_ratings': ratings_data.get('total_count', 0),
                    'avg_target_price': ratings_data.get('avg_target_price', 0),
                    'rating_distribution': ratings_data.get('rating_distribution', {}),
                    'latest_ratings': ratings_data.get('ratings', [])[:3]  # 最近3条评级
                }
            
            # 整合回购信息
            if isinstance(repurchase_result, DataResponse) and repurchase_result.success:
                repurchase_data = repurchase_result.data
                overview['stock_repurchases'] = {
                    'repurchase_count': repurchase_data.get('total_count', 0),
                    'total_amount': repurchase_data.get('total_amount', 0),
                    'recent_repurchases': repurchase_data.get('repurchases', [])[:2]  # 最近2条回购
                }
            
            # 整合解禁信息
            if isinstance(float_result, DataResponse) and float_result.success:
                float_data = float_result.data
                overview['share_float_schedule'] = {
                    'upcoming_floats': float_data.get('total_count', 0),
                    'major_float_count': float_data.get('major_float_count', 0),
                    'near_term_floats': float_data.get('near_term_major_floats', [])[:3]  # 近期重要解禁
                }
            
            # 生成投资建议评分 (0-100)
            investment_score = 50  # 基准分
            risk_factors = []
            opportunity_factors = []
            
            # 基于机构评级调整
            if 'institutional_ratings' in overview:
                ratings_info = overview['institutional_ratings']
                if ratings_info['total_ratings'] > 0:
                    # 正面评级加分
                    positive_ratings = sum([
                        ratings_info['rating_distribution'].get('买入', 0),
                        ratings_info['rating_distribution'].get('增持', 0),
                        ratings_info['rating_distribution'].get('推荐', 0)
                    ])
                    total_ratings = ratings_info['total_ratings']
                    if total_ratings > 0:
                        positive_ratio = positive_ratings / total_ratings
                        investment_score += positive_ratio * 20
                        if positive_ratio > 0.6:
                            opportunity_factors.append("机构评级积极")
                        elif positive_ratio < 0.3:
                            risk_factors.append("机构评级谨慎")
            
            # 基于回购情况调整
            if 'stock_repurchases' in overview:
                repurchase_info = overview['stock_repurchases']
                if repurchase_info['repurchase_count'] > 0:
                    investment_score += 10
                    opportunity_factors.append("公司实施股份回购")
            
            # 基于解禁情况调整
            if 'share_float_schedule' in overview:
                float_info = overview['share_float_schedule']
                if float_info['major_float_count'] > 0:
                    investment_score -= float_info['major_float_count'] * 5
                    risk_factors.append(f"近期有{float_info['major_float_count']}次重大解禁")
            
            overview['investment_analysis'] = {
                'investment_score': max(0, min(100, investment_score)),
                'risk_factors': risk_factors,
                'opportunity_factors': opportunity_factors,
                'recommendation': (
                    '积极关注' if investment_score > 70 else
                    '谨慎乐观' if investment_score > 50 else
                    '保持观望' if investment_score > 30 else
                    '规避风险'
                )
            }
            
            overview['data_completeness'] = len([
                k for k in ['institutional_ratings', 'stock_repurchases', 'share_float_schedule'] 
                if k in overview
            ]) / 3
            
            return DataResponse.success(
                data=overview,
                message=f"获取{symbol}专业数据概览成功，投资评分{investment_score:.1f}/100"
            )
            
        except Exception as e:
            self.logger.error(f"获取专业数据概览失败: {str(e)}")
            return DataResponse.error(f"专业数据概览获取失败: {str(e)}")
    
    async def get_service_statistics(self) -> Dict[str, Any]:
        """获取专业数据服务统计信息"""
        return {
            'service_name': 'tushare_professional_client',
            'supported_apis': [
                'stk_surv',      # 机构评级
                'repurchase',    # 股票回购  
                'share_float',   # 限售股解禁
                'opt_basic'      # 期权基本信息
            ],
            'quota_limit': self.daily_quota_limit,
            'professional_features': True,
            'target_users': 'tushare_2000_credit_users',
            'data_sources': ['tushare_pro'],
            'update_frequency': 'daily',
            'quality_grade': 'professional_grade'
        }
    
    def __del__(self):
        """清理资源"""
        if hasattr(self, 'executor'):
            self.executor.shutdown(wait=True)


# 全局专业数据客户端实例
tushare_professional_client = None

def get_tushare_professional_client(token: str) -> TushareProfessionalClient:
    """获取Tushare专业数据客户端单例"""
    global tushare_professional_client
    if tushare_professional_client is None:
        tushare_professional_client = TushareProfessionalClient(token)
    return tushare_professional_client


# 便捷访问函数
async def get_institutional_ratings(symbol: str, token: str) -> DataResponse[Dict[str, Any]]:
    """获取机构评级数据的便捷函数"""
    client = get_tushare_professional_client(token)
    if not await client.initialize():
        return DataResponse.error("Tushare专业客户端初始化失败")
    return await client.get_institutional_ratings(symbol)


async def get_stock_repurchases(symbol: str, token: str) -> DataResponse[Dict[str, Any]]:
    """获取股票回购数据的便捷函数"""
    client = get_tushare_professional_client(token)
    if not await client.initialize():
        return DataResponse.error("Tushare专业客户端初始化失败")
    return await client.get_stock_repurchases(symbol)


async def get_professional_overview(symbol: str, token: str) -> DataResponse[Dict[str, Any]]:
    """获取专业数据概览的便捷函数"""
    client = get_tushare_professional_client(token)
    if not await client.initialize():
        return DataResponse.error("Tushare专业客户端初始化失败")
    return await client.get_professional_data_overview(symbol)