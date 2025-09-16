"""
Risk Attribution Analysis Implementation

Version: 1.0.0
Last Update: 2025-08-28
Author: Portfolio Service Team
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Any
from decimal import Decimal
import asyncio
import logging
from datetime import datetime, timedelta

from L_SERVICE.portfolio_service.interfaces.portfolio_interfaces import IRiskAttributor
from L_SERVICE.portfolio_service.models.portfolio_models import Attribution, Position, AttributionType
from L_SERVICE.base.decorators.service_decorators import (
    track_performance, handle_service_errors,
    with_caching, validate_inputs, with_rate_limiting
)


class RiskAttributor(IRiskAttributor):
    """风险归因分析器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self._attribution_cache = {}
        
        # 归因分析配置
        self.config = {
            'attribution_models': ['brinson_fachler', 'brinson_hood_beebower', 'attribution_analysis'],
            'sector_classification': 'GICS',  # 或 'SW' (申万)
            'style_factors': ['size', 'value', 'profitability', 'investment', 'momentum'],
            'currency_exposure_threshold': 0.05,
            'min_attribution_period': 30  # 最小归因分析期间（天）
        }
    
    @track_performance
    @handle_service_errors
    @with_caching(ttl_seconds=1800)
    @validate_inputs 
    @with_rate_limiting(max_calls=20, window_seconds=60)
    async def analyze_performance_attribution(self,
                                            portfolio_id: str,
                                            benchmark_id: str,
                                            start_date: datetime,
                                            end_date: datetime,
                                            attribution_type: AttributionType) -> Attribution:
        """绩效归因分析"""
        
        try:
            # 验证分析期间
            period_days = (end_date - start_date).days
            if period_days < self.config['min_attribution_period']:
                raise ValueError(f"归因分析期间至少需要{self.config['min_attribution_period']}天")
            
            # 根据归因类型选择方法
            if attribution_type == AttributionType.BRINSON_FACHLER:
                attribution_results = await self._brinson_fachler_attribution(
                    portfolio_id, benchmark_id, start_date, end_date
                )
            elif attribution_type == AttributionType.SECTOR_BASED:
                attribution_results = await self._sector_based_attribution(
                    portfolio_id, benchmark_id, start_date, end_date
                )
            elif attribution_type == AttributionType.STYLE_BASED:
                attribution_results = await self._style_based_attribution(
                    portfolio_id, benchmark_id, start_date, end_date
                )
            else:  # FACTOR_BASED
                attribution_results = await self._factor_based_attribution(
                    portfolio_id, benchmark_id, start_date, end_date
                )
            
            # 创建归因对象
            attribution = Attribution(
                id=f"attr_{portfolio_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                portfolio_id=portfolio_id,
                benchmark_id=benchmark_id,
                start_date=start_date,
                end_date=end_date,
                attribution_type=attribution_type,
                total_return=attribution_results['total_return'],
                benchmark_return=attribution_results['benchmark_return'],
                active_return=attribution_results['active_return'],
                allocation_effect=attribution_results['allocation_effect'],
                selection_effect=attribution_results['selection_effect'],
                interaction_effect=attribution_results['interaction_effect'],
                attribution_metadata=attribution_results.get('metadata', {})
            )
            
            self.logger.info(f"绩效归因分析完成 - 组合: {portfolio_id}, 类型: {attribution_type.value}, "
                           f"主动收益: {attribution.active_return:.4f}")
            
            return attribution
            
        except Exception as e:
            self.logger.error(f"绩效归因分析失败: {str(e)}")
            raise
    
    async def _brinson_fachler_attribution(self,
                                         portfolio_id: str,
                                         benchmark_id: str,
                                         start_date: datetime,
                                         end_date: datetime) -> Dict[str, Any]:
        """Brinson-Fachler归因模型"""
        
        try:
            # 获取组合和基准的行业配置和收益数据
            portfolio_data = await self._get_portfolio_sector_data(portfolio_id, start_date, end_date)
            benchmark_data = await self._get_benchmark_sector_data(benchmark_id, start_date, end_date)
            
            sectors = set(portfolio_data.keys()) | set(benchmark_data.keys())
            
            allocation_effect = Decimal('0')
            selection_effect = Decimal('0')
            interaction_effect = Decimal('0')
            
            sector_attribution = {}
            
            for sector in sectors:
                # 组合和基准的权重和收益
                port_weight = Decimal(str(portfolio_data.get(sector, {}).get('weight', 0)))
                bench_weight = Decimal(str(benchmark_data.get(sector, {}).get('weight', 0)))
                port_return = Decimal(str(portfolio_data.get(sector, {}).get('return', 0)))
                bench_return = Decimal(str(benchmark_data.get(sector, {}).get('return', 0)))
                
                # Brinson-Fachler归因
                # 配置效应：(wp - wb) × rb
                alloc_effect = (port_weight - bench_weight) * bench_return
                
                # 选择效应：wb × (rp - rb) 
                select_effect = bench_weight * (port_return - bench_return)
                
                # 交互效应：(wp - wb) × (rp - rb)
                interact_effect = (port_weight - bench_weight) * (port_return - bench_return)
                
                allocation_effect += alloc_effect
                selection_effect += select_effect
                interaction_effect += interact_effect
                
                sector_attribution[sector] = {
                    'allocation_effect': alloc_effect,
                    'selection_effect': select_effect,
                    'interaction_effect': interact_effect,
                    'total_effect': alloc_effect + select_effect + interact_effect,
                    'portfolio_weight': port_weight,
                    'benchmark_weight': bench_weight,
                    'portfolio_return': port_return,
                    'benchmark_return': bench_return
                }
            
            # 总收益计算
            total_return = sum(Decimal(str(portfolio_data.get(s, {}).get('weight', 0))) * 
                             Decimal(str(portfolio_data.get(s, {}).get('return', 0))) 
                             for s in portfolio_data)
            
            benchmark_return = sum(Decimal(str(benchmark_data.get(s, {}).get('weight', 0))) * 
                                 Decimal(str(benchmark_data.get(s, {}).get('return', 0))) 
                                 for s in benchmark_data)
            
            active_return = total_return - benchmark_return
            
            return {
                'total_return': total_return,
                'benchmark_return': benchmark_return,
                'active_return': active_return,
                'allocation_effect': allocation_effect,
                'selection_effect': selection_effect,
                'interaction_effect': interaction_effect,
                'metadata': {
                    'model': 'brinson_fachler',
                    'sectors_analyzed': len(sectors),
                    'sector_attribution': sector_attribution,
                    'attribution_sum': allocation_effect + selection_effect + interaction_effect,
                    'residual': active_return - (allocation_effect + selection_effect + interaction_effect)
                }
            }
            
        except Exception as e:
            self.logger.error(f"Brinson-Fachler归因失败: {str(e)}")
            raise
    
    async def sector_attribution(self,
                                portfolio_positions: List[Position],
                                benchmark_weights: Dict[str, Decimal]) -> Dict[str, Dict[str, Decimal]]:
        """行业归因分析"""
        
        try:
            # 获取行业分类映射
            sector_mapping = await self._get_sector_mapping([pos.symbol for pos in portfolio_positions])
            
            # 按行业汇总组合权重
            portfolio_sectors = {}
            total_portfolio_value = sum(pos.market_value for pos in portfolio_positions)
            
            for position in portfolio_positions:
                sector = sector_mapping.get(position.symbol, '其他')
                
                if sector not in portfolio_sectors:
                    portfolio_sectors[sector] = {
                        'weight': Decimal('0'),
                        'positions': [],
                        'total_value': Decimal('0')
                    }
                
                weight = position.market_value / total_portfolio_value if total_portfolio_value > 0 else Decimal('0')
                portfolio_sectors[sector]['weight'] += weight
                portfolio_sectors[sector]['positions'].append(position)
                portfolio_sectors[sector]['total_value'] += position.market_value
            
            # 行业归因结果
            sector_results = {}
            
            for sector, port_data in portfolio_sectors.items():
                bench_weight = benchmark_weights.get(sector, Decimal('0'))
                port_weight = port_data['weight']
                
                # 计算行业收益（基于持仓收益）
                sector_return = Decimal('0')
                if port_data['positions']:
                    sector_return = sum(pos.unrealized_pnl / (pos.avg_price * pos.quantity) 
                                      for pos in port_data['positions']
                                      if pos.avg_price * pos.quantity > 0) / len(port_data['positions'])
                
                sector_results[sector] = {
                    'portfolio_weight': port_weight,
                    'benchmark_weight': bench_weight,
                    'overweight': port_weight - bench_weight,
                    'sector_return': sector_return,
                    'contribution_to_return': port_weight * sector_return,
                    'num_stocks': len(port_data['positions']),
                    'sector_value': port_data['total_value']
                }
            
            return sector_results
            
        except Exception as e:
            self.logger.error(f"行业归因分析失败: {str(e)}")
            return {}
    
    async def style_attribution(self,
                               portfolio_positions: List[Position],
                               style_factors: Dict[str, Dict[str, Decimal]]) -> Dict[str, Decimal]:
        """风格归因分析"""
        
        try:
            style_exposures = {}
            total_portfolio_value = sum(pos.market_value for pos in portfolio_positions)
            
            # 初始化风格因子
            for factor in self.config['style_factors']:
                style_exposures[factor] = Decimal('0')
            
            # 计算组合对各风格因子的暴露
            for position in portfolio_positions:
                symbol = position.symbol
                weight = position.market_value / total_portfolio_value if total_portfolio_value > 0 else Decimal('0')
                
                for factor in self.config['style_factors']:
                    factor_loading = style_factors.get(symbol, {}).get(factor, Decimal('0'))
                    style_exposures[factor] += weight * factor_loading
            
            # 计算风格因子收益贡献
            style_contributions = {}
            
            for factor, exposure in style_exposures.items():
                # 简化：假设因子收益从外部获取
                factor_return = Decimal('0.02')  # 模拟因子收益
                
                contribution = exposure * factor_return
                style_contributions[f'{factor}_exposure'] = exposure
                style_contributions[f'{factor}_contribution'] = contribution
                style_contributions[f'{factor}_return'] = factor_return
            
            # 计算总的风格效应
            total_style_effect = sum(style_contributions[k] for k in style_contributions 
                                   if k.endswith('_contribution'))
            
            style_contributions['total_style_effect'] = total_style_effect
            
            return style_contributions
            
        except Exception as e:
            self.logger.error(f"风格归因分析失败: {str(e)}")
            return {}
    
    async def currency_attribution(self,
                                 portfolio_positions: List[Position]) -> Dict[str, Decimal]:
        """货币归因分析"""
        
        try:
            # 对于A股市场，主要是人民币，但可能有港股通等外币资产
            currency_exposures = {
                'CNY': Decimal('0'),  # 人民币
                'HKD': Decimal('0'),  # 港币（港股通）
                'USD': Decimal('0'),  # 美元（可能的ADR或其他）
            }
            
            total_portfolio_value = sum(pos.market_value for pos in portfolio_positions)
            
            # 计算各货币暴露
            for position in portfolio_positions:
                weight = position.market_value / total_portfolio_value if total_portfolio_value > 0 else Decimal('0')
                
                # 根据股票代码判断货币类型
                symbol = position.symbol
                if symbol.endswith('.HK') or '09' <= symbol[:2] <= '09':  # 港股通
                    currency_exposures['HKD'] += weight
                elif symbol.endswith('.US'):  # 美股
                    currency_exposures['USD'] += weight
                else:  # A股
                    currency_exposures['CNY'] += weight
            
            # 货币收益贡献（简化模拟）
            currency_returns = {
                'CNY': Decimal('0'),      # 基准货币
                'HKD': Decimal('0.001'),  # 人民币相对港币升值
                'USD': Decimal('-0.002')  # 人民币相对美元贬值
            }
            
            currency_contributions = {}
            total_currency_effect = Decimal('0')
            
            for currency, exposure in currency_exposures.items():
                if exposure > self.config['currency_exposure_threshold']:
                    currency_return = currency_returns.get(currency, Decimal('0'))
                    contribution = exposure * currency_return
                    
                    currency_contributions[f'{currency}_exposure'] = exposure
                    currency_contributions[f'{currency}_return'] = currency_return
                    currency_contributions[f'{currency}_contribution'] = contribution
                    
                    total_currency_effect += contribution
            
            currency_contributions['total_currency_effect'] = total_currency_effect
            
            return currency_contributions
            
        except Exception as e:
            self.logger.error(f"货币归因分析失败: {str(e)}")
            return {}
    
    async def _get_portfolio_sector_data(self,
                                       portfolio_id: str,
                                       start_date: datetime,
                                       end_date: datetime) -> Dict[str, Dict[str, float]]:
        """获取组合行业数据"""
        
        # 模拟行业数据
        # 实际实现中需要从数据库或外部服务获取
        return {
            '金融': {'weight': 0.25, 'return': 0.08},
            '科技': {'weight': 0.30, 'return': 0.12},
            '消费': {'weight': 0.20, 'return': 0.06},
            '医药': {'weight': 0.15, 'return': 0.10},
            '其他': {'weight': 0.10, 'return': 0.04}
        }
    
    async def _get_benchmark_sector_data(self,
                                       benchmark_id: str,
                                       start_date: datetime,
                                       end_date: datetime) -> Dict[str, Dict[str, float]]:
        """获取基准行业数据"""
        
        # 模拟基准数据（如沪深300行业分布）
        return {
            '金融': {'weight': 0.28, 'return': 0.07},
            '科技': {'weight': 0.25, 'return': 0.09},
            '消费': {'weight': 0.22, 'return': 0.05},
            '医药': {'weight': 0.12, 'return': 0.08},
            '其他': {'weight': 0.13, 'return': 0.03}
        }
    
    async def _get_sector_mapping(self, symbols: List[str]) -> Dict[str, str]:
        """获取股票行业分类映射"""
        
        # 简化的行业分类（基于股票代码前缀）
        sector_mapping = {}
        
        for symbol in symbols:
            code_prefix = symbol[:3] if '.' in symbol else symbol[:3]
            
            if code_prefix in ['000', '001', '002', '003']:  # 深市主板/中小板
                if code_prefix in ['000']:
                    sector_mapping[symbol] = '金融' if symbol.startswith('00000') else '消费'
                else:
                    sector_mapping[symbol] = '科技'
            elif code_prefix in ['300']:  # 创业板
                sector_mapping[symbol] = '科技'
            elif code_prefix in ['600', '601', '603']:  # 沪市主板
                if code_prefix in ['600']:
                    sector_mapping[symbol] = '金融' if symbol.startswith('6000') else '工业'
                else:
                    sector_mapping[symbol] = '金融'
            else:
                sector_mapping[symbol] = '其他'
        
        return sector_mapping
    
    async def _sector_based_attribution(self,
                                      portfolio_id: str,
                                      benchmark_id: str,
                                      start_date: datetime,
                                      end_date: datetime) -> Dict[str, Any]:
        """基于行业的归因分析"""
        
        try:
            portfolio_sectors = await self._get_portfolio_sector_data(portfolio_id, start_date, end_date)
            benchmark_sectors = await self._get_benchmark_sector_data(benchmark_id, start_date, end_date)
            
            # 计算行业层面的归因
            sector_attributions = {}
            total_allocation = Decimal('0')
            total_selection = Decimal('0')
            
            all_sectors = set(portfolio_sectors.keys()) | set(benchmark_sectors.keys())
            
            for sector in all_sectors:
                port_data = portfolio_sectors.get(sector, {'weight': 0, 'return': 0})
                bench_data = benchmark_sectors.get(sector, {'weight': 0, 'return': 0})
                
                port_weight = Decimal(str(port_data['weight']))
                bench_weight = Decimal(str(bench_data['weight']))
                port_return = Decimal(str(port_data['return']))
                bench_return = Decimal(str(bench_data['return']))
                
                # 行业配置效应
                allocation_effect = (port_weight - bench_weight) * bench_return
                
                # 行业选择效应  
                selection_effect = bench_weight * (port_return - bench_return)
                
                total_allocation += allocation_effect
                total_selection += selection_effect
                
                sector_attributions[sector] = {
                    'allocation_effect': allocation_effect,
                    'selection_effect': selection_effect,
                    'total_effect': allocation_effect + selection_effect
                }
            
            # 计算总收益
            total_portfolio_return = sum(Decimal(str(data['weight'])) * Decimal(str(data['return'])) 
                                       for data in portfolio_sectors.values())
            total_benchmark_return = sum(Decimal(str(data['weight'])) * Decimal(str(data['return'])) 
                                       for data in benchmark_sectors.values())
            
            return {
                'total_return': total_portfolio_return,
                'benchmark_return': total_benchmark_return,
                'active_return': total_portfolio_return - total_benchmark_return,
                'allocation_effect': total_allocation,
                'selection_effect': total_selection,
                'interaction_effect': Decimal('0'),  # 简化模型中为0
                'metadata': {
                    'model': 'sector_based',
                    'sectors': list(all_sectors),
                    'sector_attributions': sector_attributions
                }
            }
            
        except Exception as e:
            self.logger.error(f"行业归因分析失败: {str(e)}")
            raise
    
    async def _style_based_attribution(self,
                                     portfolio_id: str,
                                     benchmark_id: str,
                                     start_date: datetime,
                                     end_date: datetime) -> Dict[str, Any]:
        """基于风格的归因分析"""
        
        try:
            # 模拟风格因子数据
            style_factors = {
                'size': {'portfolio': 0.3, 'benchmark': 0.1, 'return': 0.02},      # 大小盘
                'value': {'portfolio': -0.2, 'benchmark': 0.0, 'return': 0.01},    # 价值成长
                'profitability': {'portfolio': 0.4, 'benchmark': 0.2, 'return': 0.03},  # 盈利能力
                'investment': {'portfolio': -0.1, 'benchmark': 0.0, 'return': -0.01},   # 投资风格
                'momentum': {'portfolio': 0.2, 'benchmark': 0.1, 'return': 0.015}       # 动量
            }
            
            style_attribution = {}
            total_style_effect = Decimal('0')
            
            for factor, data in style_factors.items():
                port_exposure = Decimal(str(data['portfolio']))
                bench_exposure = Decimal(str(data['benchmark']))
                factor_return = Decimal(str(data['return']))
                
                # 风格因子贡献
                style_effect = (port_exposure - bench_exposure) * factor_return
                total_style_effect += style_effect
                
                style_attribution[factor] = {
                    'portfolio_exposure': port_exposure,
                    'benchmark_exposure': bench_exposure,
                    'factor_return': factor_return,
                    'style_effect': style_effect
                }
            
            # 模拟总收益
            total_return = Decimal('0.08')
            benchmark_return = Decimal('0.06')
            
            return {
                'total_return': total_return,
                'benchmark_return': benchmark_return,
                'active_return': total_return - benchmark_return,
                'allocation_effect': total_style_effect,
                'selection_effect': Decimal('0'),  # 简化
                'interaction_effect': Decimal('0'),
                'metadata': {
                    'model': 'style_based',
                    'style_attribution': style_attribution,
                    'total_style_effect': total_style_effect
                }
            }
            
        except Exception as e:
            self.logger.error(f"风格归因分析失败: {str(e)}")
            raise
    
    async def _factor_based_attribution(self,
                                      portfolio_id: str,
                                      benchmark_id: str,
                                      start_date: datetime,
                                      end_date: datetime) -> Dict[str, Any]:
        """基于因子的归因分析"""
        
        try:
            # 多因子模型归因
            factors = {
                'market': {'beta': 0.9, 'return': 0.06},       # 市场因子
                'smb': {'beta': 0.2, 'return': 0.02},          # 规模因子
                'hml': {'beta': -0.1, 'return': 0.01},         # 价值因子
                'rmw': {'beta': 0.3, 'return': 0.015},         # 盈利因子
                'cma': {'beta': -0.05, 'return': -0.005},      # 投资因子
                'mom': {'beta': 0.15, 'return': 0.012}         # 动量因子
            }
            
            factor_contributions = {}
            total_factor_return = Decimal('0')
            
            for factor_name, factor_data in factors.items():
                beta = Decimal(str(factor_data['beta']))
                factor_return = Decimal(str(factor_data['return']))
                
                contribution = beta * factor_return
                total_factor_return += contribution
                
                factor_contributions[factor_name] = {
                    'beta': beta,
                    'factor_return': factor_return,
                    'contribution': contribution
                }
            
            # 特异性收益（阿尔法）
            total_return = Decimal('0.085')
            idiosyncratic_return = total_return - total_factor_return
            
            return {
                'total_return': total_return,
                'benchmark_return': Decimal('0.06'),  # 模拟基准
                'active_return': total_return - Decimal('0.06'),
                'allocation_effect': total_factor_return,
                'selection_effect': idiosyncratic_return,
                'interaction_effect': Decimal('0'),
                'metadata': {
                    'model': 'factor_based',
                    'factor_contributions': factor_contributions,
                    'total_systematic_return': total_factor_return,
                    'idiosyncratic_return': idiosyncratic_return,
                    'r_squared': 0.75  # 模拟拟合优度
                }
            }
            
        except Exception as e:
            self.logger.error(f"因子归因分析失败: {str(e)}")
            raise