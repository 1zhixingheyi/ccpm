"""
组合服务存储适配器

为组合服务提供专门的存储层适配功能，封装底层存储操作为业务友好的接口
"""

import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime
from decimal import Decimal
import logging

from L_STORAGE.managers.unified_storage_manager import UnifiedStorageManager


class PortfolioStorageAdapter:
    """组合服务存储适配器"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(f"{__name__}.PortfolioStorageAdapter")
        self._storage_manager = None
    
    async def initialize(self) -> None:
        """初始化存储适配器"""
        try:
            self._storage_manager = UnifiedStorageManager(self.config.get('storage', {}))
            await self._storage_manager.connect_all()
            self.logger.info("组合服务存储适配器初始化完成")
        except Exception as e:
            self.logger.error(f"存储适配器初始化失败: {e}")
            raise
    
    async def get_portfolio_info(self, portfolio_id: str) -> Optional[Dict[str, Any]]:
        """获取组合信息"""
        try:
            # 先从HOT层(Redis)获取
            hot_key = f"portfolio:info:{portfolio_id}"
            response = await self._storage_manager.retrieve(hot_key)
            
            if response.success and response.data:
                self.logger.debug(f"从HOT层获取到组合信息: {portfolio_id}")
                return response.data
            
            # 模拟从COOL层(MySQL)获取组合基础信息
            portfolio_data = {
                'portfolio_id': portfolio_id,
                'name': f'Portfolio_{portfolio_id}',
                'total_assets': 1000000.0,  # 模拟100万总资产
                'used_capital': 600000.0,   # 模拟已用资金60万
                'available_cash': 400000.0, # 模拟可用现金40万
                'creation_date': datetime.now().isoformat(),
                'status': 'active'
            }
            
            # 缓存到HOT层
            await self._storage_manager.store(hot_key, portfolio_data, ttl=300)  # 5分钟缓存
            
            return portfolio_data
            
        except Exception as e:
            self.logger.error(f"获取组合信息失败: {portfolio_id}, {e}")
            return None
    
    async def get_position_by_symbol(self, symbol: str) -> Optional[Dict[str, Any]]:
        """根据股票代码获取持仓"""
        try:
            # 先从HOT层查找
            hot_key = f"position:symbol:{symbol}"
            response = await self._storage_manager.retrieve(hot_key)
            
            if response.success and response.data:
                return response.data
            
            # 模拟查询持仓数据
            # 实际实现应该查询COOL层(MySQL)的持仓表
            position_data = {
                'symbol': symbol,
                'quantity': 0,
                'market_value': 0,
                'avg_cost': 0,
                'unrealized_pnl': 0,
                'update_time': datetime.now().isoformat()
            }
            
            return position_data
            
        except Exception as e:
            self.logger.error(f"获取持仓信息失败: {symbol}, {e}")
            return None
    
    async def get_portfolio_positions(self, portfolio_id: str) -> List[Dict[str, Any]]:
        """获取组合所有持仓"""
        try:
            # 从缓存获取
            cache_key = f"portfolio:positions:{portfolio_id}"
            response = await self._storage_manager.retrieve(cache_key)
            
            if response.success and response.data:
                return response.data
            
            # 模拟组合持仓数据
            # 实际实现应该查询数据库
            positions = [
                {
                    'portfolio_id': portfolio_id,
                    'symbol': '000001.SZ',
                    'quantity': 1000,
                    'market_value': 15000,
                    'avg_cost': 14.5,
                    'unrealized_pnl': 500
                },
                {
                    'portfolio_id': portfolio_id,
                    'symbol': '000002.SZ',
                    'quantity': 2000,
                    'market_value': 30000,
                    'avg_cost': 14.8,
                    'unrealized_pnl': 400
                }
            ]
            
            # 缓存结果
            await self._storage_manager.store(cache_key, positions, ttl=60)  # 1分钟缓存
            
            return positions
            
        except Exception as e:
            self.logger.error(f"获取组合持仓列表失败: {portfolio_id}, {e}")
            return []
    
    async def load_position_limits(self) -> Dict[str, Any]:
        """加载持仓限额配置"""
        try:
            cache_key = "risk:limits:position"
            response = await self._storage_manager.retrieve(cache_key)
            
            if response.success and response.data:
                return response.data
            
            # 模拟持仓限额数据
            position_limits = {
                '000001.SZ': {
                    'max_position_shares': 100000,
                    'max_position_value': 1000000,
                    'max_position_pct': 0.10,
                    'soft_limit': 800000
                },
                'default': {
                    'max_position_shares': 50000,
                    'max_position_value': 500000,
                    'max_position_pct': 0.05,
                    'soft_limit': 400000
                }
            }
            
            # 缓存配置
            await self._storage_manager.store(cache_key, position_limits, ttl=3600)  # 1小时缓存
            
            return position_limits
            
        except Exception as e:
            self.logger.error(f"加载持仓限额配置失败: {e}")
            return {}
    
    async def load_capital_limits(self) -> Dict[str, Any]:
        """加载资金限额配置"""
        try:
            cache_key = "risk:limits:capital"
            response = await self._storage_manager.retrieve(cache_key)
            
            if response.success and response.data:
                return response.data
            
            # 模拟资金限额数据
            capital_limits = {
                'portfolio_1': {
                    'total_capital': 1000000,
                    'available_capital': 400000,
                    'used_capital': 600000,
                    'intraday_limit': 800000,
                    'intraday_used': 0
                }
            }
            
            await self._storage_manager.store(cache_key, capital_limits, ttl=300)  # 5分钟缓存
            return capital_limits
            
        except Exception as e:
            self.logger.error(f"加载资金限额配置失败: {e}")
            return {}
    
    async def load_concentration_limits(self) -> Dict[str, Any]:
        """加载集中度限额配置"""
        try:
            cache_key = "risk:limits:concentration"
            response = await self._storage_manager.retrieve(cache_key)
            
            if response.success and response.data:
                return response.data
            
            # 模拟集中度限额数据
            concentration_limits = {
                'portfolio_1': {
                    'max_concentration_pct': 0.60,
                    'max_single_position_pct': 0.10,
                    'max_sector_concentration': 0.30,
                    'diversification_requirement': 10,
                    'rebalance_threshold': 0.05
                }
            }
            
            await self._storage_manager.store(cache_key, concentration_limits, ttl=3600)
            return concentration_limits
            
        except Exception as e:
            self.logger.error(f"加载集中度限额配置失败: {e}")
            return {}
    
    async def load_sector_limits(self) -> Dict[str, Any]:
        """加载行业限额配置"""
        try:
            return {}  # 简化实现
        except Exception as e:
            self.logger.error(f"加载行业限额配置失败: {e}")
            return {}
    
    async def load_leverage_limits(self) -> Dict[str, Any]:
        """加载杠杆限额配置"""
        try:
            return {}  # 简化实现
        except Exception as e:
            self.logger.error(f"加载杠杆限额配置失败: {e}")
            return {}
    
    async def get_symbol_liquidity(self, symbol: str) -> Optional[Dict[str, Any]]:
        """获取股票流动性数据"""
        try:
            # 模拟流动性数据
            liquidity_data = {
                'symbol': symbol,
                'avg_daily_volume': 1000000,  # 平均日成交量
                'bid_ask_spread_pct': 0.001,  # 买卖价差百分比
                'market_impact': 0.05,        # 市场冲击系数
                'update_time': datetime.now().isoformat()
            }
            
            return liquidity_data
            
        except Exception as e:
            self.logger.error(f"获取股票流动性数据失败: {symbol}, {e}")
            return None
    
    async def get_portfolio_leverage(self, portfolio_id: str) -> Optional[Dict[str, Any]]:
        """获取组合杠杆信息"""
        try:
            # 模拟杠杆数据
            leverage_data = {
                'portfolio_id': portfolio_id,
                'current_leverage': 1.0,  # 当前杠杆率
                'max_leverage': 2.0,      # 最大允许杠杆率
                'net_asset_value': 1000000,  # 净资产价值
                'total_asset_value': 1000000,  # 总资产价值
            }
            
            return leverage_data
            
        except Exception as e:
            self.logger.error(f"获取组合杠杆信息失败: {portfolio_id}, {e}")
            return None
    
    async def get_symbol_sector(self, symbol: str) -> Optional[Dict[str, str]]:
        """获取股票行业信息"""
        try:
            # 模拟行业数据映射
            sector_mapping = {
                '000001.SZ': {'sector_code': 'finance', 'sector_name': '金融'},
                '000002.SZ': {'sector_code': 'realestate', 'sector_name': '房地产'},
            }
            
            return sector_mapping.get(symbol)
            
        except Exception as e:
            self.logger.error(f"获取股票行业信息失败: {symbol}, {e}")
            return None
    
    async def get_sector_value(self, portfolio_id: str, sector_code: str) -> float:
        """获取行业配置价值"""
        try:
            # 模拟行业配置数据
            return 100000.0  # 简化返回固定值
        except Exception as e:
            self.logger.error(f"获取行业配置价值失败: {portfolio_id}, {sector_code}, {e}")
            return 0.0
    
    async def get_sector_position_count(self, portfolio_id: str, sector_code: str) -> int:
        """获取行业持仓数量"""
        try:
            # 模拟行业持仓数量
            return 2  # 简化返回固定值
        except Exception as e:
            self.logger.error(f"获取行业持仓数量失败: {portfolio_id}, {sector_code}, {e}")
            return 0
    
    async def query_cool(self, sql: str) -> List[Dict[str, Any]]:
        """查询COOL层(MySQL)数据"""
        try:
            # 模拟SQL查询结果
            if "portfolios" in sql:
                return [
                    {
                        'id': 'portfolio_1',
                        'name': 'Test Portfolio',
                        'status': 'active',
                        'created_at': datetime.now().isoformat()
                    }
                ]
            
            return []
            
        except Exception as e:
            self.logger.error(f"COOL层查询失败: {sql}, {e}")
            return []
    
    async def store_portfolio(self, portfolio_data: Dict[str, Any]) -> bool:
        """存储组合数据"""
        try:
            # 同时存储到HOT层和COOL层
            portfolio_id = portfolio_data.get('id', portfolio_data.get('portfolio_id'))
            
            # 存储到HOT层缓存
            hot_key = f"portfolio:info:{portfolio_id}"
            hot_response = await self._storage_manager.store(hot_key, portfolio_data, ttl=300)
            
            # 这里应该存储到COOL层(MySQL)
            # 简化实现，仅记录日志
            self.logger.info(f"存储组合数据: {portfolio_id}")
            
            return hot_response.success
            
        except Exception as e:
            self.logger.error(f"存储组合数据失败: {e}")
            return False
    
    async def close(self) -> None:
        """关闭存储适配器"""
        if self._storage_manager:
            await self._storage_manager.disconnect_all()