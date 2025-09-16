#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: market_data_download_service.py
Author: 多专家决策系统 - 数据下载服务专家
Created: 2025-09-01
Version: 1.0.0

Description:
    A股市场数据下载服务，负责从AKShare等数据源获取龙虎榜和资金流向数据，
    并将数据存储到数据库中。支持历史数据批量下载和增量更新。
    
Architecture:
    - 服务层：协调适配器层数据获取和存储层数据保存
    - 批量处理：支持大量历史数据的高效下载
    - 增量更新：智能的增量数据更新策略
    - 任务调度：支持定时任务和手动触发
    
Core Features:
    - 历史龙虎榜数据批量下载
    - 历史资金流向数据批量下载
    - 增量数据更新服务
    - 数据质量验证和清洗
    - 下载进度跟踪和统计
"""

import asyncio
import logging
from datetime import datetime, date, timedelta
from typing import List, Dict, Any, Optional, Tuple
import traceback

# 导入配置和验证器
from config.data_download_config import get_config, get_download_strategy_config

# 修复导入路径问题 - 使用相对路径和动态导入
import sys
import importlib.util
from pathlib import Path

# 动态添加项目路径
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))

# 使用动态导入避免Python数字开头模块名问题
validator_path = Path(__file__).parent.parent / "validators" / "data_quality_validator.py" 
spec = importlib.util.spec_from_file_location("data_quality_validator", validator_path)
validator_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator_module)
data_quality_validator = validator_module.data_quality_validator

# 全部使用动态导入避免相对导入问题

# 动态加载market_sentiment_client
sentiment_path = project_root / "L_ADAPTER" / "data_adapters" / "akshare_adapter" / "services" / "market_sentiment_client.py"
spec = importlib.util.spec_from_file_location("market_sentiment_client", sentiment_path)
sentiment_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sentiment_module)
market_sentiment_client = sentiment_module.MarketSentimentClient()

# 动态加载storage_service
storage_path = project_root / "L_STORAGE" / "cool_storage" / "services" / "market_data_storage_service.py"
spec = importlib.util.spec_from_file_location("market_data_storage_service", storage_path)
storage_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(storage_module)
market_data_storage_service = storage_module.MarketDataStorageService()

# 动态加载四层存储适配器
four_layer_adapter_path = project_root / "L_STORAGE" / "adapters" / "market_data_four_layer_adapter.py"
spec = importlib.util.spec_from_file_location("market_data_four_layer_adapter", four_layer_adapter_path)
four_layer_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(four_layer_module)
get_four_layer_adapter = four_layer_module.get_four_layer_adapter

# 模拟DataResponse类
from typing import Generic, TypeVar, Optional, Any
T = TypeVar('T')

class DataResponse(Generic[T]):
    def __init__(self, success: bool = True, data: T = None, message: str = ""):
        self.success = success
        self.data = data
        self.message = message


class MarketDataDownloadService:
    """A股市场数据下载服务
    
    负责协调数据获取和存储的完整流程，支持历史数据批量下载和增量更新
    """
    
    def __init__(self):
        """初始化下载服务"""
        self.logger = logging.getLogger(__name__)
        
        # 加载配置
        self.config = get_config()
        self.strategy_config = get_download_strategy_config()
        
        # 存储适配器 (新增四层存储架构)
        self.four_layer_adapter = None
        self.use_four_layer_storage = True  # 启用四层存储架构
        
        # 下载状态跟踪
        self.download_stats = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'total_records': 0,
            'stored_records': 0,
            'validated_records': 0,
            'storage_layer_stats': {},  # 新增存储层统计
            'errors': []
        }
        
        # 服务状态
        self.is_running = False
        self.current_task = None

    async def initialize(self):
        """初始化服务组件"""
        try:
            # 初始化适配器层服务
            await market_sentiment_client.initialize()
            
            # 初始化传统存储层服务 (向后兼容)
            await market_data_storage_service.initialize()
            
            # 初始化四层存储适配器 (新增)
            if self.use_four_layer_storage:
                try:
                    self.four_layer_adapter = await get_four_layer_adapter()
                    self.logger.info("✅ 四层存储适配器初始化成功")
                except Exception as e:
                    self.logger.warning(f"⚠️ 四层存储适配器初始化失败，降级到传统存储: {e}")
                    self.use_four_layer_storage = False
                    self.four_layer_adapter = None
            
            self.logger.info("✅ 市场数据下载服务初始化成功")
            
        except Exception as e:
            self.logger.error(f"❌ 下载服务初始化失败: {e}")
            raise

    async def cleanup(self):
        """清理服务资源"""
        try:
            await market_sentiment_client.cleanup()
            await market_data_storage_service.cleanup()
            
            # 清理四层存储适配器
            if self.four_layer_adapter:
                await self.four_layer_adapter.cleanup()
                
            self.logger.info("✅ 下载服务清理完成")
        except Exception as e:
            self.logger.error(f"❌ 下载服务清理失败: {e}")

    # ==================== 龙虎榜数据下载 ====================

    async def download_lhb_historical_data(self, 
                                           start_date: str,
                                           end_date: str,
                                           batch_days: int = 7) -> Dict[str, Any]:
        """下载历史龙虎榜数据
        
        Args:
            start_date: 开始日期 (YYYYMMDD格式)
            end_date: 结束日期 (YYYYMMDD格式)  
            batch_days: 批次天数，每批次下载的天数
            
        Returns:
            Dict[str, Any]: 下载结果统计
        """
        self.is_running = True
        self.current_task = f"download_lhb_historical_data_{start_date}_{end_date}"
        
        try:
            self.logger.info(f"开始下载历史龙虎榜数据: {start_date} 到 {end_date}")
            
            # 重置统计
            self._reset_stats()
            
            # 生成日期批次
            date_batches = self._generate_date_batches(start_date, end_date, batch_days)
            
            total_records = 0
            total_stored = 0
            
            for batch_start, batch_end in date_batches:
                try:
                    self.logger.info(f"下载龙虎榜数据批次: {batch_start} - {batch_end}")
                    
                    # 获取龙虎榜详情数据
                    lhb_response = await market_sentiment_client.get_lhb_detail(
                        batch_start, batch_end
                    )
                    
                    self.download_stats['total_requests'] += 1
                    
                    if lhb_response.success and lhb_response.data:
                        # 数据质量验证
                        validation_result = await data_quality_validator.validate_lhb_detail_data(lhb_response.data)
                        
                        if validation_result.is_valid:
                            # 使用四层存储架构 (智能存储路由)
                            if self.use_four_layer_storage and self.four_layer_adapter:
                                # 解析日期信息用于智能存储路由
                                trade_date_obj = datetime.strptime(batch_end, '%Y%m%d').date()
                                
                                # 四层存储架构存储
                                four_layer_result = await self.four_layer_adapter.store_lhb_data(
                                    validation_result.valid_data, trade_date_obj
                                )
                                
                                if four_layer_result['success']:
                                    storage_result = {
                                        'inserted': four_layer_result.get('stored_records', 0),
                                        'updated': 0,
                                        'storage_layers': four_layer_result.get('storage_layers', []),
                                        'cache_stored': four_layer_result.get('cache_stored', False)
                                    }
                                    
                                    # 更新存储层统计
                                    self.download_stats['storage_layer_stats'] = four_layer_result.get('storage_layers', [])
                                    
                                    self.logger.info(f"✅ 四层存储成功: {four_layer_result['storage_layers']}, 缓存: {four_layer_result['cache_stored']}")
                                else:
                                    # 四层存储失败，降级到传统存储
                                    self.logger.warning(f"⚠️ 四层存储失败，降级到传统存储: {four_layer_result.get('errors', [])}")
                                    storage_result = await market_data_storage_service.store_lhb_detail_batch(validation_result.valid_data)
                            else:
                                # 传统存储 (向后兼容)
                                storage_result = await market_data_storage_service.store_lhb_detail_batch(validation_result.valid_data)
                            
                            self.download_stats['validated_records'] += len(validation_result.valid_data)
                            
                            # 记录数据质量警告
                            if validation_result.warnings:
                                for warning in validation_result.warnings:
                                    self.logger.warning(f"数据质量警告: {warning}")
                        else:
                            self.logger.error(f"数据验证失败: {validation_result.errors}")
                            continue
                        
                        total_records += len(lhb_response.data)
                        total_stored += storage_result.get('inserted', 0) + storage_result.get('updated', 0)
                        
                        self.download_stats['successful_requests'] += 1
                        
                        self.logger.info(
                            f"批次完成: 获取{len(lhb_response.data)}条数据, "
                            f"存储{storage_result['inserted']}条新数据, "
                            f"更新{storage_result['updated']}条数据"
                        )
                        
                        # 避免API限流，批次间休息
                        await asyncio.sleep(2)
                        
                    else:
                        self.download_stats['failed_requests'] += 1
                        error_msg = f"龙虎榜数据获取失败: {batch_start}-{batch_end}, {lhb_response.message}"
                        self.download_stats['errors'].append(error_msg)
                        self.logger.warning(error_msg)
                
                except Exception as e:
                    self.download_stats['failed_requests'] += 1
                    error_msg = f"龙虎榜数据批次处理失败 {batch_start}-{batch_end}: {e}"
                    self.download_stats['errors'].append(error_msg)
                    self.logger.error(error_msg)
                    continue
            
            # 汇总结果
            result = {
                'task': self.current_task,
                'start_date': start_date,
                'end_date': end_date,
                'total_batches': len(date_batches),
                'successful_batches': self.download_stats['successful_requests'],
                'failed_batches': self.download_stats['failed_requests'],
                'total_records': total_records,
                'stored_records': total_stored,
                'completion_time': datetime.now().isoformat(),
                'errors': self.download_stats['errors']
            }
            
            self.logger.info(f"历史龙虎榜数据下载完成: {result}")
            return result
            
        except Exception as e:
            error_msg = f"历史龙虎榜数据下载失败: {e}"
            self.logger.error(error_msg)
            self.download_stats['errors'].append(error_msg)
            raise
        finally:
            self.is_running = False
            self.current_task = None

    async def download_lhb_stock_statistics_batch(self, symbols: List[str]) -> Dict[str, Any]:
        """批量下载个股龙虎榜统计数据
        
        Args:
            symbols: 股票代码列表
            
        Returns:
            Dict[str, Any]: 下载结果统计
        """
        self.is_running = True
        self.current_task = f"download_lhb_stock_statistics_batch_{len(symbols)}_symbols"
        
        try:
            self.logger.info(f"开始下载个股龙虎榜统计数据: {len(symbols)}只股票")
            
            self._reset_stats()
            
            total_records = 0
            total_stored = 0
            
            # 分批处理，避免API限流
            batch_size = 50
            for i in range(0, len(symbols), batch_size):
                batch_symbols = symbols[i:i + batch_size]
                
                for symbol in batch_symbols:
                    try:
                        self.logger.debug(f"下载个股龙虎榜统计: {symbol}")
                        
                        # 获取个股统计数据
                        stats_response = await market_sentiment_client.get_lhb_stock_statistic(symbol)
                        
                        self.download_stats['total_requests'] += 1
                        
                        if stats_response.success and stats_response.data:
                            # 存储数据
                            storage_result = await market_data_storage_service.store_lhb_stock_statistics_batch(stats_response.data)
                            
                            total_records += len(stats_response.data)
                            total_stored += storage_result['inserted'] + storage_result['updated']
                            
                            self.download_stats['successful_requests'] += 1
                        else:
                            self.download_stats['failed_requests'] += 1
                            error_msg = f"个股统计数据获取失败: {symbol}, {stats_response.message}"
                            self.download_stats['errors'].append(error_msg)
                        
                        # API限流控制
                        await asyncio.sleep(0.5)
                        
                    except Exception as e:
                        self.download_stats['failed_requests'] += 1
                        error_msg = f"个股统计数据处理失败 {symbol}: {e}"
                        self.download_stats['errors'].append(error_msg)
                        self.logger.error(error_msg)
                        continue
                
                # 批次间休息
                self.logger.info(f"完成批次 {i//batch_size + 1}/{(len(symbols)-1)//batch_size + 1}")
                await asyncio.sleep(2)
            
            result = {
                'task': self.current_task,
                'total_symbols': len(symbols),
                'successful_requests': self.download_stats['successful_requests'],
                'failed_requests': self.download_stats['failed_requests'],
                'total_records': total_records,
                'stored_records': total_stored,
                'completion_time': datetime.now().isoformat(),
                'errors': self.download_stats['errors']
            }
            
            self.logger.info(f"个股龙虎榜统计数据下载完成: {result}")
            return result
            
        except Exception as e:
            error_msg = f"个股龙虎榜统计数据下载失败: {e}"
            self.logger.error(error_msg)
            raise
        finally:
            self.is_running = False
            self.current_task = None

    # ==================== 资金流向数据下载 ====================

    async def download_fund_flow_batch(self, 
                                       symbols: List[str],
                                       period: str = "daily") -> Dict[str, Any]:
        """批量下载个股资金流向数据
        
        Args:
            symbols: 股票代码列表
            period: 数据周期 (daily/realtime)
            
        Returns:
            Dict[str, Any]: 下载结果统计
        """
        self.is_running = True
        self.current_task = f"download_fund_flow_batch_{len(symbols)}_symbols_{period}"
        
        try:
            self.logger.info(f"开始下载个股资金流向数据: {len(symbols)}只股票, 周期: {period}")
            
            self._reset_stats()
            
            total_records = 0
            total_stored = 0
            
            # 分批处理
            batch_size = 30  # 资金流向数据较大，减小批次
            for i in range(0, len(symbols), batch_size):
                batch_symbols = symbols[i:i + batch_size]
                
                for symbol in batch_symbols:
                    try:
                        self.logger.debug(f"下载资金流向数据: {symbol} ({period})")
                        
                        # 获取资金流向数据
                        fund_response = await market_sentiment_client.get_fund_flow(symbol, period)
                        
                        self.download_stats['total_requests'] += 1
                        
                        if fund_response.success and fund_response.data:
                            # 使用四层存储架构 (智能存储路由)
                            if self.use_four_layer_storage and self.four_layer_adapter:
                                # 四层存储架构存储
                                four_layer_result = await self.four_layer_adapter.store_fund_flow_data(
                                    fund_response.data, symbol
                                )
                                
                                if four_layer_result['success']:
                                    storage_result = {
                                        'inserted': four_layer_result.get('stored_records', 0),
                                        'updated': 0,
                                        'storage_layers': four_layer_result.get('storage_layers', []),
                                        'cache_stored': four_layer_result.get('cache_stored', False)
                                    }
                                    
                                    self.logger.debug(f"✅ 资金流向四层存储成功: {symbol}, 层级: {four_layer_result['storage_layers']}")
                                else:
                                    # 四层存储失败，降级到传统存储
                                    self.logger.warning(f"⚠️ 资金流向四层存储失败，降级到传统存储: {four_layer_result.get('errors', [])}")
                                    storage_result = await market_data_storage_service.store_fund_flow_individual_batch(fund_response.data)
                            else:
                                # 传统存储 (向后兼容)
                                storage_result = await market_data_storage_service.store_fund_flow_individual_batch(fund_response.data)
                            
                            total_records += len(fund_response.data)
                            total_stored += storage_result.get('inserted', 0) + storage_result.get('updated', 0)
                            
                            self.download_stats['successful_requests'] += 1
                        else:
                            self.download_stats['failed_requests'] += 1
                            error_msg = f"资金流向数据获取失败: {symbol}, {fund_response.message}"
                            self.download_stats['errors'].append(error_msg)
                        
                        # API限流控制
                        await asyncio.sleep(1)  # 资金流向API较慢，增加间隔
                        
                    except Exception as e:
                        self.download_stats['failed_requests'] += 1
                        error_msg = f"资金流向数据处理失败 {symbol}: {e}"
                        self.download_stats['errors'].append(error_msg)
                        self.logger.error(error_msg)
                        continue
                
                # 批次进度
                self.logger.info(f"完成批次 {i//batch_size + 1}/{(len(symbols)-1)//batch_size + 1}")
                await asyncio.sleep(3)  # 批次间较长休息
            
            result = {
                'task': self.current_task,
                'total_symbols': len(symbols),
                'period': period,
                'successful_requests': self.download_stats['successful_requests'],
                'failed_requests': self.download_stats['failed_requests'],
                'total_records': total_records,
                'stored_records': total_stored,
                'completion_time': datetime.now().isoformat(),
                'errors': self.download_stats['errors']
            }
            
            self.logger.info(f"个股资金流向数据下载完成: {result}")
            return result
            
        except Exception as e:
            error_msg = f"个股资金流向数据下载失败: {e}"
            self.logger.error(error_msg)
            raise
        finally:
            self.is_running = False
            self.current_task = None

    # ==================== 综合下载任务 ====================

    async def download_complete_market_data(self,
                                            symbols: List[str],
                                            start_date: str,
                                            end_date: str) -> Dict[str, Any]:
        """下载完整的市场数据（龙虎榜+资金流向）
        
        Args:
            symbols: 股票代码列表
            start_date: 开始日期 (YYYYMMDD格式)
            end_date: 结束日期 (YYYYMMDD格式)
            
        Returns:
            Dict[str, Any]: 下载结果统计
        """
        self.is_running = True
        self.current_task = f"download_complete_market_data_{len(symbols)}_symbols"
        
        try:
            self.logger.info(f"开始下载完整市场数据: {len(symbols)}只股票, 时间范围: {start_date}-{end_date}")
            
            results = {}
            
            # 1. 下载历史龙虎榜数据
            self.logger.info("第1步: 下载历史龙虎榜数据")
            lhb_result = await self.download_lhb_historical_data(start_date, end_date)
            results['lhb_historical'] = lhb_result
            
            # 2. 下载个股龙虎榜统计
            self.logger.info("第2步: 下载个股龙虎榜统计")
            lhb_stats_result = await self.download_lhb_stock_statistics_batch(symbols)
            results['lhb_statistics'] = lhb_stats_result
            
            # 3. 下载个股资金流向（日线）
            self.logger.info("第3步: 下载个股资金流向数据")
            fund_flow_result = await self.download_fund_flow_batch(symbols, "daily")
            results['fund_flow'] = fund_flow_result
            
            # 汇总统计
            summary = {
                'task': self.current_task,
                'total_symbols': len(symbols),
                'date_range': f"{start_date} - {end_date}",
                'completion_time': datetime.now().isoformat(),
                'tasks_completed': len(results),
                'total_records': sum(r.get('total_records', 0) for r in results.values()),
                'total_stored': sum(r.get('stored_records', 0) for r in results.values()),
                'success_rate': self._calculate_success_rate(results),
                'details': results
            }
            
            self.logger.info(f"完整市场数据下载完成: 总记录{summary['total_records']}条, 存储{summary['total_stored']}条")
            return summary
            
        except Exception as e:
            error_msg = f"完整市场数据下载失败: {e}"
            self.logger.error(error_msg)
            raise
        finally:
            self.is_running = False
            self.current_task = None

    # ==================== 增量更新服务 ====================

    async def incremental_update_today(self) -> Dict[str, Any]:
        """增量更新今日数据
        
        Returns:
            Dict[str, Any]: 更新结果
        """
        today = datetime.now().strftime('%Y%m%d')
        
        self.logger.info(f"开始增量更新今日数据: {today}")
        
        results = {}
        
        try:
            # 1. 更新今日龙虎榜数据
            lhb_result = await self.download_lhb_historical_data(today, today, 1)
            results['lhb_today'] = lhb_result
            
            # 2. 获取活跃股票列表（简化：使用固定列表）
            active_symbols = self._get_active_symbols()
            
            # 3. 更新活跃股票的资金流向（实时数据）
            fund_flow_result = await self.download_fund_flow_batch(active_symbols, "realtime")
            results['fund_flow_realtime'] = fund_flow_result
            
            summary = {
                'update_date': today,
                'completion_time': datetime.now().isoformat(),
                'results': results
            }
            
            self.logger.info(f"今日增量更新完成: {summary}")
            return summary
            
        except Exception as e:
            error_msg = f"增量更新失败: {e}"
            self.logger.error(error_msg)
            raise

    # ==================== 工具方法 ====================

    def _generate_date_batches(self, start_date: str, end_date: str, batch_days: int) -> List[Tuple[str, str]]:
        """生成日期批次
        
        Args:
            start_date: 开始日期
            end_date: 结束日期
            batch_days: 批次天数
            
        Returns:
            List[Tuple[str, str]]: 日期批次列表
        """
        batches = []
        
        start = datetime.strptime(start_date, '%Y%m%d').date()
        end = datetime.strptime(end_date, '%Y%m%d').date()
        
        current = start
        while current <= end:
            batch_end = min(current + timedelta(days=batch_days - 1), end)
            batches.append((
                current.strftime('%Y%m%d'),
                batch_end.strftime('%Y%m%d')
            ))
            current = batch_end + timedelta(days=1)
        
        return batches

    def _reset_stats(self):
        """重置下载统计"""
        self.download_stats = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'total_records': 0,
            'stored_records': 0,
            'errors': []
        }

    def _get_active_symbols(self) -> List[str]:
        """获取活跃股票列表（简化实现）
        
        Returns:
            List[str]: 股票代码列表
        """
        # 简化实现：返回常见的蓝筹股代码
        return [
            "000001.SZ",  # 平安银行
            "000002.SZ",  # 万科A
            "600000.SH",  # 浦发银行
            "600036.SH",  # 招商银行
            "600519.SH",  # 贵州茅台
            "000858.SZ",  # 五粮液
            "002415.SZ",  # 海康威视
            "300059.SZ",  # 东方财富
        ]

    def _calculate_success_rate(self, results: Dict[str, Any]) -> float:
        """计算成功率
        
        Args:
            results: 结果字典
            
        Returns:
            float: 成功率
        """
        total_requests = sum(r.get('successful_requests', 0) + r.get('failed_requests', 0) for r in results.values())
        successful_requests = sum(r.get('successful_requests', 0) for r in results.values())
        
        return round(successful_requests / total_requests * 100, 2) if total_requests > 0 else 0

    def get_current_status(self) -> Dict[str, Any]:
        """获取当前服务状态
        
        Returns:
            Dict[str, Any]: 服务状态
        """
        status = {
            'is_running': self.is_running,
            'current_task': self.current_task,
            'stats': self.download_stats.copy(),
            'storage_architecture': 'four_layer' if self.use_four_layer_storage else 'traditional'
        }
        
        # 添加四层存储统计信息 (如果可用)
        if self.use_four_layer_storage and self.four_layer_adapter:
            try:
                # 这里是异步调用，在同步方法中需要特殊处理
                status['four_layer_enabled'] = True
                status['storage_layers'] = self.download_stats.get('storage_layer_stats', [])
            except Exception as e:
                self.logger.debug(f"获取四层存储统计失败: {e}")
                status['four_layer_enabled'] = False
        else:
            status['four_layer_enabled'] = False
        
        return status
    
    async def get_storage_performance_stats(self) -> Dict[str, Any]:
        """获取存储性能统计 (异步方法)
        
        Returns:
            Dict[str, Any]: 存储性能统计
        """
        stats = {
            'service_stats': self.download_stats.copy(),
            'storage_type': 'four_layer' if self.use_four_layer_storage else 'traditional',
            'four_layer_available': self.four_layer_adapter is not None
        }
        
        # 获取四层存储详细统计
        if self.use_four_layer_storage and self.four_layer_adapter:
            try:
                four_layer_stats = await self.four_layer_adapter.get_storage_stats()
                stats['four_layer_stats'] = four_layer_stats
                stats['performance_summary'] = {
                    'cache_hit_ratio': four_layer_stats.get('cache_hit_ratio', '0%'),
                    'total_records': four_layer_stats.get('total_records', 0),
                    'layer_distribution': four_layer_stats.get('layer_hits', {}),
                    'avg_response_time': four_layer_stats.get('avg_response_time', '0s')
                }
            except Exception as e:
                self.logger.error(f"获取四层存储统计失败: {e}")
                stats['four_layer_error'] = str(e)
        
        return stats


# ==================== 全局服务实例 ====================

market_data_download_service = MarketDataDownloadService()


__all__ = [
    'MarketDataDownloadService',
    'market_data_download_service'
]