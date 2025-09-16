#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
增强交易服务层
L_SERVICE层 - 增强接口业务服务实现

Author: 量化交易系统开发团队
Date: 2025-09-02
Version: 1.0
Purpose: 提供41个数据接口的统一业务服务
"""

import logging
import asyncio
from typing import Dict, List, Optional, Any, Union
from datetime import datetime
import pandas as pd

# 导入适配器
from L_ADAPTER.qmt_trading_adapter.qmt_trading_interface import QMTTradingAdapter, QMTAdapterFactory
from L_ADAPTER.tushare_financial_adapter.tushare_financial_interface import TushareFinancialAdapter, TushareAdapterFactory
from L_ADAPTER.akshare_market_adapter.akshare_market_interface import AKShareMarketAdapter, AKShareAdapterFactory

logger = logging.getLogger(__name__)

class EnhancedTradingService:
    """增强交易服务 - 统一41个接口的业务服务层"""
    
    def __init__(self, config: Dict[str, Any]):
        """初始化增强交易服务"""
        import os
        self.config = config
        self.tushare_token = config.get('tushare_token') or os.getenv('TUSHARE_TOKEN')
        
        # 初始化适配器
        self.qmt_adapter = None
        self.tushare_adapter = None
        self.akshare_adapter = None
        
        self._initialize_adapters()
    
    def _initialize_adapters(self):
        """初始化所有适配器"""
        try:
            # QMT实盘交易适配器
            self.qmt_adapter = QMTAdapterFactory.create_trading_adapter(
                config=self.config.get('qmt_config', {})
            )
            
            # Tushare财务数据适配器
            self.tushare_adapter = TushareAdapterFactory.create_financial_adapter(
                token=self.tushare_token
            )
            
            # AKShare市场数据适配器
            self.akshare_adapter = AKShareAdapterFactory.create_market_adapter(
                timeout=self.config.get('akshare_timeout', 30)
            )
            
            logger.info("所有数据适配器初始化成功")
            
        except Exception as e:
            logger.error(f"适配器初始化失败: {e}")
            raise
    
    # ================================
    # P0级QMT实盘交易服务
    # ================================
    
    async def place_stock_order(self, account_id: str, stock_code: str, 
                               order_type: str, volume: int, price: float = 0,
                               order_mode: str = 'limit') -> Dict[str, Any]:
        """
        股票下单服务
        
        Args:
            account_id: 账户ID
            stock_code: 股票代码
            order_type: 订单类型 ('buy', 'sell')
            volume: 数量
            price: 价格
            order_mode: 下单模式 ('limit', 'market')
            
        Returns:
            Dict: 下单结果
        """
        try:
            # 转换参数
            qmt_order_type = 23 if order_type.lower() == 'buy' else 24
            qmt_price_type = 11 if order_mode == 'limit' else 12
            
            result = await self.qmt_adapter.order_stock(
                account_id=account_id,
                stock_code=stock_code,
                order_type=qmt_order_type,
                volume=volume,
                price_type=qmt_price_type,
                price=price
            )
            
            # 业务逻辑处理
            if result.get('status') == 0:
                await self._log_trading_activity(account_id, 'ORDER_PLACED', result)
                
            return {
                'service': 'enhanced_trading',
                'interface': '买卖下单',
                'success': result.get('status') == 0,
                'data': result,
                'timestamp': datetime.now()
            }
            
        except Exception as e:
            logger.error(f"股票下单服务失败: {e}")
            return {
                'service': 'enhanced_trading',
                'interface': '买卖下单',
                'success': False,
                'error': str(e),
                'timestamp': datetime.now()
            }
    
    async def get_account_info(self, account_id: str) -> Dict[str, Any]:
        """获取账户信息服务"""
        try:
            result = await self.qmt_adapter.query_stock_asset(account_id)
            
            # 业务逻辑：添加风险评估
            if result:
                risk_assessment = self._assess_account_risk(result)
                result['risk_assessment'] = risk_assessment
            
            return {
                'service': 'enhanced_trading',
                'interface': '账户资产',
                'success': bool(result),
                'data': result,
                'timestamp': datetime.now()
            }
            
        except Exception as e:
            logger.error(f"账户信息服务失败: {e}")
            return {'success': False, 'error': str(e)}
    
    async def get_stock_positions(self, account_id: str, stock_code: str = None) -> Dict[str, Any]:
        """获取股票持仓服务"""
        try:
            positions = await self.qmt_adapter.query_stock_positions(account_id, stock_code)
            
            # 业务逻辑：计算持仓分析
            if positions:
                position_analysis = self._analyze_positions(positions)
                
            return {
                'service': 'enhanced_trading',
                'interface': '股票持仓',
                'success': bool(positions),
                'data': {
                    'positions': positions,
                    'analysis': position_analysis if positions else None,
                    'total_count': len(positions)
                },
                'timestamp': datetime.now()
            }
            
        except Exception as e:
            logger.error(f"持仓查询服务失败: {e}")
            return {'success': False, 'error': str(e)}
    
    async def get_order_status(self, account_id: str, order_id: str = None) -> Dict[str, Any]:
        """获取委托状态服务"""
        try:
            orders = await self.qmt_adapter.query_stock_orders(account_id, order_id)
            
            return {
                'service': 'enhanced_trading',
                'interface': '委托订单状态',
                'success': bool(orders),
                'data': {
                    'orders': orders,
                    'total_count': len(orders)
                },
                'timestamp': datetime.now()
            }
            
        except Exception as e:
            logger.error(f"委托状态服务失败: {e}")
            return {'success': False, 'error': str(e)}
    
    async def cancel_order(self, account_id: str, order_id: str) -> Dict[str, Any]:
        """撤销委托服务"""
        try:
            result = await self.qmt_adapter.cancel_order_stock(account_id, order_id)
            
            # 业务逻辑：记录撤单活动
            if result.get('cancel_result') == 0:
                await self._log_trading_activity(account_id, 'ORDER_CANCELLED', result)
            
            return {
                'service': 'enhanced_trading',
                'interface': '撤销委托',
                'success': result.get('cancel_result') == 0,
                'data': result,
                'timestamp': datetime.now()
            }
            
        except Exception as e:
            logger.error(f"撤销委托服务失败: {e}")
            return {'success': False, 'error': str(e)}
    
    # ================================
    # P1级Tushare财务数据服务
    # ================================
    
    async def get_financial_indicators(self, ts_code: str, **kwargs) -> Dict[str, Any]:
        """获取财务指标服务"""
        try:
            df = await self.tushare_adapter.get_financial_indicators(ts_code, **kwargs)
            
            # 业务逻辑：财务分析
            analysis = None
            if not df.empty:
                analysis = self._analyze_financial_indicators(df)
            
            return {
                'service': 'enhanced_trading',
                'interface': '关键财务比率',
                'success': not df.empty,
                'data': {
                    'raw_data': df.to_dict('records') if not df.empty else [],
                    'analysis': analysis,
                    'record_count': len(df)
                },
                'timestamp': datetime.now()
            }
            
        except Exception as e:
            logger.error(f"财务指标服务失败: {e}")
            return {'success': False, 'error': str(e)}
    
    async def get_top_list_data(self, trade_date: str = None) -> Dict[str, Any]:
        """获取龙虎榜数据服务"""
        try:
            df = await self.tushare_adapter.get_top_list(trade_date)
            
            return {
                'service': 'enhanced_trading',
                'interface': '龙虎榜上榜数据',
                'success': not df.empty,
                'data': {
                    'top_list': df.to_dict('records') if not df.empty else [],
                    'trade_date': trade_date,
                    'record_count': len(df)
                },
                'timestamp': datetime.now()
            }
            
        except Exception as e:
            logger.error(f"龙虎榜数据服务失败: {e}")
            return {'success': False, 'error': str(e)}
    
    async def get_company_announcements(self, ts_code: str = None, **kwargs) -> Dict[str, Any]:
        """获取公司公告服务"""
        try:
            df = await self.tushare_adapter.get_announcements(ts_code, **kwargs)
            
            return {
                'service': 'enhanced_trading',
                'interface': '上市公司公告',
                'success': not df.empty,
                'data': {
                    'announcements': df.to_dict('records') if not df.empty else [],
                    'ts_code': ts_code,
                    'record_count': len(df)
                },
                'timestamp': datetime.now()
            }
            
        except Exception as e:
            logger.error(f"公司公告服务失败: {e}")
            return {'success': False, 'error': str(e)}
    
    async def get_trade_calendar(self, **kwargs) -> Dict[str, Any]:
        """获取交易日历服务"""
        try:
            df = await self.tushare_adapter.get_trade_calendar(**kwargs)
            
            return {
                'service': 'enhanced_trading',
                'interface': 'A股交易日历',
                'success': not df.empty,
                'data': {
                    'calendar': df.to_dict('records') if not df.empty else [],
                    'record_count': len(df)
                },
                'timestamp': datetime.now()
            }
            
        except Exception as e:
            logger.error(f"交易日历服务失败: {e}")
            return {'success': False, 'error': str(e)}
    
    # ================================
    # P2级AKShare市场数据服务
    # ================================
    
    async def get_stock_fund_flow(self, stock_code: str, market: str = 'sz') -> Dict[str, Any]:
        """获取个股资金流向服务"""
        try:
            df = await self.akshare_adapter.get_individual_fund_flow(stock_code, market)
            
            return {
                'service': 'enhanced_trading',
                'interface': '个股资金净流入',
                'success': not df.empty,
                'data': {
                    'fund_flow': df.to_dict('records') if not df.empty else [],
                    'stock_code': f"{stock_code}.{market.upper()}",
                    'record_count': len(df)
                },
                'timestamp': datetime.now()
            }
            
        except Exception as e:
            logger.error(f"个股资金流向服务失败: {e}")
            return {'success': False, 'error': str(e)}
    
    async def get_market_fund_flow_rank(self, indicator: str = '今日') -> Dict[str, Any]:
        """获取市场资金流向排名服务"""
        try:
            df = await self.akshare_adapter.get_market_fund_flow_rank(indicator)
            
            return {
                'service': 'enhanced_trading',
                'interface': '全市场资金流向',
                'success': not df.empty,
                'data': {
                    'ranking': df.to_dict('records') if not df.empty else [],
                    'indicator': indicator,
                    'record_count': len(df)
                },
                'timestamp': datetime.now()
            }
            
        except Exception as e:
            logger.error(f"市场资金流向服务失败: {e}")
            return {'success': False, 'error': str(e)}
    
    async def get_commodity_prices(self) -> Dict[str, Any]:
        """获取商品价格服务"""
        try:
            df = await self.akshare_adapter.get_commodity_spot_price()
            
            return {
                'service': 'enhanced_trading',
                'interface': '商品现货价格',
                'success': not df.empty,
                'data': {
                    'commodities': df.to_dict('records') if not df.empty else [],
                    'record_count': len(df)
                },
                'timestamp': datetime.now()
            }
            
        except Exception as e:
            logger.error(f"商品价格服务失败: {e}")
            return {'success': False, 'error': str(e)}
    
    async def get_industry_board_data(self) -> Dict[str, Any]:
        """获取行业板块数据服务"""
        try:
            df = await self.akshare_adapter.get_industry_board_data()
            
            return {
                'service': 'enhanced_trading',
                'interface': '行业板块数据',
                'success': not df.empty,
                'data': {
                    'industry_boards': df.to_dict('records') if not df.empty else [],
                    'record_count': len(df)
                },
                'timestamp': datetime.now()
            }
            
        except Exception as e:
            logger.error(f"行业板块数据服务失败: {e}")
            return {'success': False, 'error': str(e)}
    
    async def get_concept_board_data(self) -> Dict[str, Any]:
        """获取概念板块数据服务"""
        try:
            df = await self.akshare_adapter.get_concept_board_data()
            
            return {
                'service': 'enhanced_trading',
                'interface': '概念板块数据',
                'success': not df.empty,
                'data': {
                    'concept_boards': df.to_dict('records') if not df.empty else [],
                    'record_count': len(df)
                },
                'timestamp': datetime.now()
            }
            
        except Exception as e:
            logger.error(f"概念板块数据服务失败: {e}")
            return {'success': False, 'error': str(e)}
    
    # ================================
    # 辅助业务逻辑方法
    # ================================
    
    def _assess_account_risk(self, account_data: Dict) -> Dict[str, Any]:
        """评估账户风险"""
        try:
            total_asset = float(account_data.get('total_asset', 0))
            available_cash = float(account_data.get('available_cash', 0))
            market_value = float(account_data.get('market_value', 0))
            
            # 计算风险指标
            cash_ratio = available_cash / total_asset if total_asset > 0 else 0
            position_ratio = market_value / total_asset if total_asset > 0 else 0
            
            risk_level = 'LOW'
            if position_ratio > 0.9:
                risk_level = 'HIGH'
            elif position_ratio > 0.7:
                risk_level = 'MEDIUM'
            
            return {
                'cash_ratio': cash_ratio,
                'position_ratio': position_ratio,
                'risk_level': risk_level,
                'recommendation': self._get_risk_recommendation(risk_level)
            }
            
        except Exception as e:
            logger.error(f"风险评估失败: {e}")
            return {'error': str(e)}
    
    def _analyze_positions(self, positions: List[Dict]) -> Dict[str, Any]:
        """分析持仓结构"""
        try:
            if not positions:
                return {}
            
            total_market_value = sum(float(p.get('market_value', 0)) for p in positions)
            total_profit_loss = sum(float(p.get('profit_loss', 0)) for p in positions)
            
            # 计算持仓集中度
            position_weights = []
            for position in positions:
                weight = float(position.get('market_value', 0)) / total_market_value if total_market_value > 0 else 0
                position_weights.append(weight)
            
            max_weight = max(position_weights) if position_weights else 0
            
            return {
                'total_positions': len(positions),
                'total_market_value': total_market_value,
                'total_profit_loss': total_profit_loss,
                'profit_loss_ratio': total_profit_loss / total_market_value * 100 if total_market_value > 0 else 0,
                'max_position_weight': max_weight,
                'concentration_risk': 'HIGH' if max_weight > 0.3 else 'MEDIUM' if max_weight > 0.2 else 'LOW'
            }
            
        except Exception as e:
            logger.error(f"持仓分析失败: {e}")
            return {'error': str(e)}
    
    def _analyze_financial_indicators(self, df: pd.DataFrame) -> Dict[str, Any]:
        """分析财务指标"""
        try:
            if df.empty:
                return {}
            
            # 提取关键指标
            latest_data = df.iloc[0] if len(df) > 0 else {}
            
            analysis = {
                'profitability': {
                    'roe': float(latest_data.get('roe', 0)) if pd.notna(latest_data.get('roe')) else None,
                    'roa': float(latest_data.get('roa', 0)) if pd.notna(latest_data.get('roa')) else None,
                    'gross_margin': float(latest_data.get('gross_margin', 0)) if pd.notna(latest_data.get('gross_margin')) else None
                },
                'liquidity': {
                    'current_ratio': float(latest_data.get('current_ratio', 0)) if pd.notna(latest_data.get('current_ratio')) else None
                },
                'valuation': {
                    'pe': float(latest_data.get('pe', 0)) if pd.notna(latest_data.get('pe')) else None,
                    'pb': float(latest_data.get('pb', 0)) if pd.notna(latest_data.get('pb')) else None
                }
            }
            
            return analysis
            
        except Exception as e:
            logger.error(f"财务指标分析失败: {e}")
            return {'error': str(e)}
    
    def _get_risk_recommendation(self, risk_level: str) -> str:
        """获取风险建议"""
        recommendations = {
            'LOW': '资金配置较为安全，可适当增加仓位',
            'MEDIUM': '仓位适中，注意控制风险',
            'HIGH': '仓位过重，建议适当减仓控制风险'
        }
        return recommendations.get(risk_level, '无建议')
    
    async def _log_trading_activity(self, account_id: str, activity_type: str, data: Dict):
        """记录交易活动日志"""
        try:
            log_entry = {
                'account_id': account_id,
                'activity_type': activity_type,
                'data': data,
                'timestamp': datetime.now()
            }
            
            # 实际项目中应该保存到数据库
            logger.info(f"交易活动记录: {log_entry}")
            
        except Exception as e:
            logger.error(f"交易活动记录失败: {e}")
    
    # ================================
    # 批量服务接口
    # ================================
    
    async def get_comprehensive_market_data(self) -> Dict[str, Any]:
        """获取综合市场数据服务"""
        try:
            results = {}
            
            # 并发获取多个市场数据
            tasks = [
                self.get_market_fund_flow_rank('今日'),
                self.get_commodity_prices(),
                self.akshare_adapter.get_stock_board_industry(),
                self.akshare_adapter.get_stock_board_concept()
            ]
            
            task_names = [
                'market_fund_flow',
                'commodity_prices', 
                'industry_boards',
                'concept_boards'
            ]
            
            task_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for name, result in zip(task_names, task_results):
                if isinstance(result, Exception):
                    results[name] = {'success': False, 'error': str(result)}
                else:
                    results[name] = result
            
            return {
                'service': 'enhanced_trading',
                'interface': '综合市场数据',
                'success': True,
                'data': results,
                'timestamp': datetime.now()
            }
            
        except Exception as e:
            logger.error(f"综合市场数据服务失败: {e}")
            return {'success': False, 'error': str(e)}
    
    def get_supported_interfaces(self) -> Dict[str, List[str]]:
        """获取支持的接口列表"""
        return {
            'P0_QMT_Trading': [
                '买卖下单', '账户资产', '股票持仓', '委托订单状态', '撤销委托'
            ],
            'P1_Tushare_Financial': [
                '关键财务比率', '龙虎榜上榜数据', '上市公司公告', 'A股交易日历'
            ],
            'P2_AKShare_Market': [
                '个股资金净流入', '全市场资金流向', '商品现货价格', '申万行业分类', '概念板块轮动'
            ]
        }