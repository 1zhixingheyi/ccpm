#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
混合架构数据下载器
L_SERVICE层 - 智能路由多系统融合方案

Author: 量化交易系统开发团队
Date: 2025-09-02
Version: 1.0
Purpose: 融合unified_data_downloader和market_data_download_service的混合架构
"""

import sys
import logging
import asyncio
from typing import Dict, List, Optional, Any, Union
from datetime import datetime
import pandas as pd
from abc import ABC, abstractmethod
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

logger = logging.getLogger(__name__)

class HybridDataInterface(ABC):
    """混合数据接口抽象基类"""
    
    @abstractmethod
    async def download_data(self, interface_name: str, **kwargs) -> pd.DataFrame:
        """下载数据统一接口"""
        pass
    
    @abstractmethod
    def get_supported_interfaces(self) -> List[str]:
        """获取支持的接口列表"""
        pass

class UnifiedDownloaderAdapter(HybridDataInterface):
    """unified_data_downloader适配器"""
    
    def __init__(self):
        self.downloader = None
        self._initialize_downloader()
    
    def _initialize_downloader(self):
        """初始化unified_data_downloader"""
        try:
            from L_STORAGE.unified_data_downloader import UnifiedDataDownloader
            self.downloader = UnifiedDataDownloader()
            logger.info("✅ UnifiedDataDownloader初始化成功")
        except Exception as e:
            logger.error(f"❌ UnifiedDataDownloader初始化失败: {e}")
            raise
    
    async def download_data(self, interface_name: str, **kwargs) -> pd.DataFrame:
        """通过unified_data_downloader下载数据"""
        try:
            # 使用unified_data_downloader的标准接口
            result = await self.downloader.download_interface_data(interface_name, kwargs)
            
            if result and 'data' in result:
                return result['data']
            
            logger.warning(f"⚠️ unified_data_downloader未返回数据: {interface_name}")
            return pd.DataFrame()
            
        except Exception as e:
            logger.error(f"❌ unified_data_downloader下载失败 {interface_name}: {e}")
            raise

    def get_supported_interfaces(self) -> List[str]:
        """获取unified_data_downloader支持的接口"""
        # 当前unified_data_downloader的13个接口
        return [
            'stock_board_concept_name_em',    # 概念板块数据
            'stock_board_industry_name_em',   # 行业板块数据  
            'stock_individual_fund_flow_rank', # 资金流向排名
            'get_market_data',                # QMT实时行情
            'balancesheet',                   # 资产负债表数据
            'cashflow',                       # 现金流量表数据
            'daily',                          # 日线行情数据
            'daily_basic',                    # 每日基本面数据
            'income',                         # 利润表数据
            'moneyflow',                      # 个股资金流向
            'stock_basic',                    # 股票基本信息
            'top10_holders',                  # 前十大股东信息
            'trade_cal'                       # A股交易日历
        ]

class MarketDataServiceAdapter(HybridDataInterface):
    """market_data_download_service适配器"""
    
    def __init__(self):
        self.service = None
        self._initialize_service()
    
    def _initialize_service(self):
        """初始化market_data_download_service"""
        try:
            from L_SERVICE.market_data_service.services.market_data_download_service import MarketDataDownloadService
            self.service = MarketDataDownloadService()
            logger.info("✅ MarketDataDownloadService初始化成功")
        except Exception as e:
            logger.error(f"❌ MarketDataDownloadService初始化失败: {e}")
            raise
    
    async def download_data(self, interface_name: str, **kwargs) -> pd.DataFrame:
        """通过market_data_download_service下载数据"""
        try:
            # 映射接口名到market_data_service的方法
            method_map = {
                'stock_zh_a_hist_min_em': 'download_minute_data',
                'stock_zh_a_spot_em': 'download_realtime_quotes',
                'subscribe_quote': 'download_realtime_subscription',
                'stock_zt_pool_em': 'download_limit_up_stocks'
            }
            
            if interface_name in method_map:
                method_name = method_map[interface_name]
                method = getattr(self.service, method_name, None)
                
                if method:
                    result = await method(**kwargs)
                    return result if isinstance(result, pd.DataFrame) else pd.DataFrame(result)
            
            logger.warning(f"⚠️ market_data_service不支持接口: {interface_name}")
            return pd.DataFrame()
            
        except Exception as e:
            logger.error(f"❌ market_data_service下载失败 {interface_name}: {e}")
            raise

    def get_supported_interfaces(self) -> List[str]:
        """获取market_data_service支持的接口"""
        # market_data_service主要提供的补充接口
        return [
            'stock_zh_a_hist_min_em',    # 1分钟K线数据
            'stock_zh_a_hist_min_em_5',  # 5分钟K线数据
            'stock_zh_a_spot_em',        # 实时快照数据
            'subscribe_quote',           # 实时订阅推送
            'stock_zt_pool_em',          # 涨停板股票池
            'stock_lhb_em',              # 龙虎榜数据
            'macro_china_money_supply',  # 货币供应量
            'futures_main_sina',         # 期货主力连续
            'fund_etf_hist_em',          # ETF历史净值
            'option_50etf_spot_sina',    # 50ETF期权
            'bond_zh_us_rate',           # 中美国债收益率
            'stock_hk_index_spot_em',    # 港股指数
            'stock_us_index_spot_sina',  # 美股指数
            'currency_hist',             # 人民币汇率
            'futures_spot_price'         # 商品现货价格
        ]

class HybridDataDownloader:
    """混合架构数据下载器 - 智能路由核心"""
    
    def __init__(self):
        self.adapters: Dict[str, HybridDataInterface] = {}
        self.interface_routing: Dict[str, str] = {}
        self._initialize_adapters()
        self._build_routing_table()
    
    def _initialize_adapters(self):
        """初始化所有适配器"""
        try:
            # 初始化两个适配器
            self.adapters['unified'] = UnifiedDownloaderAdapter()
            self.adapters['market_service'] = MarketDataServiceAdapter()
            
            logger.info("✅ 混合架构适配器初始化完成")
            
        except Exception as e:
            logger.error(f"❌ 适配器初始化失败: {e}")
            raise
    
    def _build_routing_table(self):
        """构建智能路由表"""
        # 为每个接口指定最优的适配器
        
        # unified_data_downloader优先处理的接口 (已经在数据库配置)
        unified_interfaces = self.adapters['unified'].get_supported_interfaces()
        for interface in unified_interfaces:
            self.interface_routing[interface] = 'unified'
        
        # market_data_service补充处理的接口
        market_service_interfaces = self.adapters['market_service'].get_supported_interfaces()
        for interface in market_service_interfaces:
            if interface not in self.interface_routing:  # 避免重复
                self.interface_routing[interface] = 'market_service'
        
        logger.info(f"📋 路由表构建完成: {len(self.interface_routing)}个接口")
        logger.info(f"   - unified_data_downloader: {len(unified_interfaces)}个接口")
        logger.info(f"   - market_data_service: {len([i for i in market_service_interfaces if i not in unified_interfaces])}个接口")
    
    async def download_data(self, interface_name: str, **kwargs) -> Dict[str, Any]:
        """
        智能路由下载数据
        
        Args:
            interface_name: 接口名称
            **kwargs: 下载参数
            
        Returns:
            Dict: 标准化下载结果
        """
        start_time = datetime.now()
        
        try:
            # 路由到合适的适配器
            adapter_name = self.interface_routing.get(interface_name)
            
            if not adapter_name:
                return {
                    'success': False,
                    'error': f'不支持的接口: {interface_name}',
                    'data': None,
                    'source': None,
                    'timestamp': start_time
                }
            
            adapter = self.adapters[adapter_name]
            
            # 执行下载
            logger.info(f"🔄 路由 {interface_name} -> {adapter_name}")
            data = await adapter.download_data(interface_name, **kwargs)
            
            end_time = datetime.now()
            response_time = (end_time - start_time).total_seconds() * 1000  # 毫秒
            
            return {
                'success': True,
                'data': data,
                'source': adapter_name,
                'interface': interface_name,
                'record_count': len(data) if hasattr(data, '__len__') else 0,
                'response_time_ms': response_time,
                'timestamp': start_time
            }
            
        except Exception as e:
            end_time = datetime.now()
            response_time = (end_time - start_time).total_seconds() * 1000
            
            logger.error(f"❌ 混合架构下载失败 {interface_name}: {e}")
            
            return {
                'success': False,
                'error': str(e),
                'data': None,
                'source': self.interface_routing.get(interface_name),
                'interface': interface_name,
                'response_time_ms': response_time,
                'timestamp': start_time
            }
    
    async def batch_download(self, interface_requests: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        批量下载多个接口数据
        
        Args:
            interface_requests: 接口请求列表
            [{'interface_name': 'daily', 'params': {'ts_code': '000001.SZ'}}]
            
        Returns:
            Dict: 批量下载结果汇总
        """
        results = []
        stats = {
            'total_requests': len(interface_requests),
            'successful': 0,
            'failed': 0,
            'total_records': 0
        }
        
        # 并发下载
        tasks = []
        for request in interface_requests:
            interface_name = request['interface_name']
            params = request.get('params', {})
            tasks.append(self.download_data(interface_name, **params))
        
        # 执行并发下载
        download_results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for i, result in enumerate(download_results):
            if isinstance(result, Exception):
                results.append({
                    'success': False,
                    'error': str(result),
                    'interface': interface_requests[i]['interface_name']
                })
                stats['failed'] += 1
            else:
                results.append(result)
                if result['success']:
                    stats['successful'] += 1
                    stats['total_records'] += result.get('record_count', 0)
                else:
                    stats['failed'] += 1
        
        return {
            'results': results,
            'statistics': stats,
            'timestamp': datetime.now()
        }
    
    def get_supported_interfaces(self) -> Dict[str, Any]:
        """获取所有支持的接口信息"""
        interface_info = {}
        
        for adapter_name, adapter in self.adapters.items():
            supported = adapter.get_supported_interfaces()
            for interface in supported:
                interface_info[interface] = {
                    'adapter': adapter_name,
                    'priority': 'primary' if adapter_name == 'unified' else 'supplementary'
                }
        
        return {
            'total_interfaces': len(interface_info),
            'by_adapter': {
                adapter_name: len(adapter.get_supported_interfaces()) 
                for adapter_name, adapter in self.adapters.items()
            },
            'interface_details': interface_info
        }
    
    def get_interface_coverage_analysis(self, target_interfaces: List[str]) -> Dict[str, Any]:
        """分析接口覆盖情况"""
        supported = set(self.interface_routing.keys())
        target = set(target_interfaces)
        
        covered = supported.intersection(target)
        missing = target - supported
        extra = supported - target
        
        return {
            'total_target': len(target),
            'covered': len(covered),
            'missing': len(missing),
            'extra': len(extra),
            'coverage_rate': len(covered) / len(target) * 100 if target else 0,
            'covered_interfaces': list(covered),
            'missing_interfaces': list(missing),
            'extra_interfaces': list(extra)
        }

# 全局单例
_hybrid_downloader = None

def get_hybrid_downloader() -> HybridDataDownloader:
    """获取混合下载器单例"""
    global _hybrid_downloader
    if _hybrid_downloader is None:
        _hybrid_downloader = HybridDataDownloader()
    return _hybrid_downloader

async def main():
    """测试混合架构"""
    print("🚀 混合架构数据下载器测试")
    print("=" * 60)
    
    downloader = get_hybrid_downloader()
    
    # 显示支持的接口
    supported = downloader.get_supported_interfaces()
    print(f"📋 支持接口总数: {supported['total_interfaces']}")
    for adapter, count in supported['by_adapter'].items():
        print(f"   - {adapter}: {count}个接口")
    
    # 测试几个接口
    test_requests = [
        {'interface_name': 'trade_cal', 'params': {'exchange': 'SSE', 'start_date': '20250301', 'end_date': '20250305'}},
        {'interface_name': 'stock_basic', 'params': {'list_status': 'L', 'limit': 10}},
        {'interface_name': 'daily', 'params': {'trade_date': '20250228', 'limit': 5}}
    ]
    
    print("\n🧪 执行批量测试下载:")
    result = await downloader.batch_download(test_requests)
    
    print(f"📊 批量下载结果:")
    print(f"   总请求: {result['statistics']['total_requests']}")
    print(f"   成功: {result['statistics']['successful']}")
    print(f"   失败: {result['statistics']['failed']}")
    print(f"   总记录: {result['statistics']['total_records']}")
    
    # 分析您的41个接口覆盖情况
    your_41_interfaces = [
        'stock_basic', 'daily', 'stock_zh_a_hist_min_em', 'stock_zh_a_spot_em', 
        'subscribe_quote', 'income', 'balancesheet', 'cashflow', 'fina_indicator',
        'daily_basic', 'stock_zt_pool_em', 'stock_individual_fund_flow', 
        'stock_individual_fund_flow_rank', 'stock_board_industry_name_em',
        'stock_board_concept_name_em', 'stock_board_industry_cons_em', 'top_list',
        'anns', 'news', 'order_stock', 'query_stock_asset', 'query_stock_positions',
        'query_stock_orders', 'cancel_order_stock', 'stock_zh_index_spot',
        'macro_china_money_supply', 'fut_basic', 'fund_etf_hist_em', 'trade_cal',
        'bond_zh_us_rate', 'stock_hk_index_spot_em', 'stock_us_index_spot_sina',
        'fund_etf_spot_em', 'option_50etf_spot_sina', 'macro_china_gdp',
        'macro_china_cpi', 'macro_china_pmi', 'currency_hist', 'futures_spot_price'
    ]
    
    coverage = downloader.get_interface_coverage_analysis(your_41_interfaces)
    print(f"\n📈 您的41个接口覆盖分析:")
    print(f"   覆盖率: {coverage['coverage_rate']:.1f}% ({coverage['covered']}/{coverage['total_target']})")
    print(f"   已覆盖: {len(coverage['covered_interfaces'])}个")
    print(f"   未覆盖: {len(coverage['missing_interfaces'])}个")
    
    if coverage['missing_interfaces']:
        print(f"\n❓ 未覆盖的接口 (需要添加):")
        for i, interface in enumerate(coverage['missing_interfaces'][:10], 1):
            print(f"   {i}. {interface}")
        if len(coverage['missing_interfaces']) > 10:
            print(f"   ... 还有 {len(coverage['missing_interfaces']) - 10} 个接口")

if __name__ == "__main__":
    asyncio.run(main())