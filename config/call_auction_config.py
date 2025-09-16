#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: call_auction_config.py
Author: 多专家决策系统 - 集合竞价配置专家
Created: 2025-09-01
Version: 1.0.0

Description:
    集合竞价统一配置管理，基于元项目优秀设计深度优化
    标准时间分段策略，支持三阶段智能频率控制
    完全适配五层架构的配置管理体系
    
Features:
    - 三阶段集合竞价时间管理 (9:15-9:19-9:20-9:25)
    - 智能频率控制 (10秒/1秒/3秒)
    - 优先级分级管理
    - 实时阶段检测
    - 配置验证机制
"""

import os
from datetime import time as dt_time, datetime
from typing import Dict, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
from pydantic import BaseModel, Field

class CallAuctionPhase(Enum):
    """集合竞价阶段枚举"""
    STANDARD_PERIOD = "standard_period"    # 9:15-9:19 标准监控期
    CRITICAL_PERIOD = "critical_period"    # 9:19-9:20 关键期超高频
    HIGH_FREQ_PERIOD = "high_freq_period"  # 9:20-9:25 高频监控期
    AFTERNOON_AUCTION = "afternoon_auction" # 14:57-15:00 午后集合竞价
    INACTIVE = "inactive"                  # 非集合竞价时段

class StockPriority(Enum):
    """股票优先级枚举"""
    P0_CRITICAL = "P0_CRITICAL"     # 1秒频率，最高优先级
    P1_IMPORTANT = "P1_IMPORTANT"   # 5秒频率，重要股票
    P2_NORMAL = "P2_NORMAL"         # 30秒频率，普通股票
    P3_LOW = "P3_LOW"              # 60秒频率，低优先级

@dataclass
class CallAuctionTimeConfig:
    """集合竞价时间配置"""
    # 早盘集合竞价时间分段
    morning_standard_start: dt_time = dt_time(9, 15)    # 标准监控期开始
    morning_standard_end: dt_time = dt_time(9, 19)      # 标准监控期结束
    morning_critical_start: dt_time = dt_time(9, 19)    # 关键期开始
    morning_critical_end: dt_time = dt_time(9, 20)      # 关键期结束
    morning_high_freq_start: dt_time = dt_time(9, 20)   # 高频期开始
    morning_high_freq_end: dt_time = dt_time(9, 25)     # 高频期结束
    
    # 午后集合竞价时间 (14:57-15:00)
    afternoon_auction_start: dt_time = dt_time(14, 57)  # 午后集合竞价开始
    afternoon_auction_end: dt_time = dt_time(15, 0)     # 午后集合竞价结束
    
    # 对应的监控频率（秒）
    standard_frequency: int = 10    # 标准监控期频率
    critical_frequency: int = 1     # 关键期超高频频率
    high_freq_frequency: int = 3    # 高频监控期频率
    afternoon_frequency: int = 2    # 午后集合竞价频率
    
    # 优先级配置
    critical_priority: int = 1      # 关键期优先级（最高）
    high_freq_priority: int = 2     # 高频期优先级（高）
    standard_priority: int = 3      # 标准期优先级（中）
    afternoon_priority: int = 2     # 午后集合竞价优先级（高）

class CallAuctionConfig(BaseModel):
    """集合竞价Pydantic配置模型"""
    time_config: CallAuctionTimeConfig = Field(default_factory=CallAuctionTimeConfig)
    
    # 股票优先级映射 (与stock_pools关联)
    stock_priority_mapping: Dict[str, StockPriority] = Field(
        default={
            "active": StockPriority.P0_CRITICAL,    # 活跃股票最高频率
            "large_cap": StockPriority.P1_IMPORTANT, # 大盘股重要频率
            "growth": StockPriority.P1_IMPORTANT,    # 成长股重要频率
            "financial": StockPriority.P2_NORMAL,    # 金融股正常频率
            "tech": StockPriority.P0_CRITICAL,       # 科技股最高频率
            "test": StockPriority.P2_NORMAL          # 测试股正常频率
        }
    )
    
    # 优先级对应的下载频率
    priority_frequency_mapping: Dict[StockPriority, int] = Field(
        default={
            StockPriority.P0_CRITICAL: 1,   # 1秒频率
            StockPriority.P1_IMPORTANT: 5,  # 5秒频率  
            StockPriority.P2_NORMAL: 30,    # 30秒频率
            StockPriority.P3_LOW: 60        # 60秒频率
        }
    )

class CallAuctionConfigManager:
    """集合竞价配置管理器"""
    
    def __init__(self):
        self.config = CallAuctionConfig()
        
    def get_current_phase(self) -> CallAuctionPhase:
        """获取当前集合竞价阶段"""
        current_time = datetime.now().time()
        tc = self.config.time_config
        
        if tc.morning_standard_start <= current_time < tc.morning_standard_end:
            return CallAuctionPhase.STANDARD_PERIOD
        elif tc.morning_critical_start <= current_time < tc.morning_critical_end:
            return CallAuctionPhase.CRITICAL_PERIOD
        elif tc.morning_high_freq_start <= current_time <= tc.morning_high_freq_end:
            return CallAuctionPhase.HIGH_FREQ_PERIOD
        elif tc.afternoon_auction_start <= current_time <= tc.afternoon_auction_end:
            return CallAuctionPhase.AFTERNOON_AUCTION
        else:
            return CallAuctionPhase.INACTIVE
    
    def get_current_frequency(self) -> int:
        """获取当前阶段的监控频率"""
        phase = self.get_current_phase()
        tc = self.config.time_config
        
        frequency_map = {
            CallAuctionPhase.STANDARD_PERIOD: tc.standard_frequency,
            CallAuctionPhase.CRITICAL_PERIOD: tc.critical_frequency,
            CallAuctionPhase.HIGH_FREQ_PERIOD: tc.high_freq_frequency,
            CallAuctionPhase.AFTERNOON_AUCTION: tc.afternoon_frequency,
            CallAuctionPhase.INACTIVE: 30  # 非活跃期默认30秒
        }
        
        return frequency_map[phase]
    
    def get_stock_priority(self, stock_pool: str) -> StockPriority:
        """获取股票池对应的优先级"""
        return self.config.stock_priority_mapping.get(
            stock_pool, StockPriority.P2_NORMAL
        )
    
    def get_stock_frequency(self, stock_pool: str) -> int:
        """获取股票池对应的下载频率"""
        priority = self.get_stock_priority(stock_pool)
        return self.config.priority_frequency_mapping[priority]
    
    def get_optimal_frequency(self, stock_pool: str) -> int:
        """获取最优下载频率 (集合竞价时间 + 股票优先级综合)"""
        auction_frequency = self.get_current_frequency()
        stock_frequency = self.get_stock_frequency(stock_pool)
        
        # 集合竞价时间内，使用更高的频率
        if self.is_auction_time():
            return min(auction_frequency, stock_frequency)
        else:
            return stock_frequency
    
    def get_current_priority(self) -> int:
        """获取当前阶段的优先级"""
        phase = self.get_current_phase()
        tc = self.config.time_config
        
        priority_map = {
            CallAuctionPhase.STANDARD_PERIOD: tc.standard_priority,
            CallAuctionPhase.CRITICAL_PERIOD: tc.critical_priority,
            CallAuctionPhase.HIGH_FREQ_PERIOD: tc.high_freq_priority,
            CallAuctionPhase.AFTERNOON_AUCTION: tc.afternoon_priority,
            CallAuctionPhase.INACTIVE: 10  # 非活跃期最低优先级
        }
        
        return priority_map[phase]
    
    def is_auction_time(self) -> bool:
        """检查是否为集合竞价时间"""
        return self.get_current_phase() != CallAuctionPhase.INACTIVE
    
    def is_critical_period(self) -> bool:
        """检查是否为关键期"""
        phase = self.get_current_phase()
        return phase in [CallAuctionPhase.CRITICAL_PERIOD, CallAuctionPhase.AFTERNOON_AUCTION]
    
    def get_phase_info(self) -> Dict[str, Any]:
        """获取当前阶段详细信息"""
        phase = self.get_current_phase()
        
        return {
            'phase': phase.value,
            'frequency': self.get_current_frequency(),
            'priority': self.get_current_priority(),
            'is_auction_time': self.is_auction_time(),
            'is_critical_period': self.is_critical_period(),
            'current_time': datetime.now().time().strftime('%H:%M:%S'),
            'description': self._get_phase_description(phase)
        }
    
    def get_download_strategy(self, stock_pool: str) -> Dict[str, Any]:
        """获取下载策略配置"""
        phase = self.get_current_phase()
        optimal_frequency = self.get_optimal_frequency(stock_pool)
        priority = self.get_stock_priority(stock_pool)
        
        return {
            'stock_pool': stock_pool,
            'stock_priority': priority.value,
            'auction_phase': phase.value,
            'optimal_frequency': optimal_frequency,
            'batch_size': self._get_optimal_batch_size(priority, phase),
            'concurrent_requests': self._get_optimal_concurrency(priority, phase),
            'retry_strategy': self._get_retry_strategy(priority),
            'data_types': self._get_optimal_data_types(phase)
        }
    
    def _get_optimal_batch_size(self, priority: StockPriority, phase: CallAuctionPhase) -> int:
        """获取最优批次大小"""
        if phase in [CallAuctionPhase.CRITICAL_PERIOD, CallAuctionPhase.AFTERNOON_AUCTION]:
            return 10  # 集合竞价关键期小批次
        elif priority == StockPriority.P0_CRITICAL:
            return 20  # 高优先级股票中批次
        else:
            return 50  # 普通股票大批次
    
    def _get_optimal_concurrency(self, priority: StockPriority, phase: CallAuctionPhase) -> int:
        """获取最优并发数"""
        if phase in [CallAuctionPhase.CRITICAL_PERIOD, CallAuctionPhase.AFTERNOON_AUCTION]:
            return 3  # 集合竞价期间低并发，避免超限
        elif priority == StockPriority.P0_CRITICAL:
            return 5  # 高优先级股票中并发
        else:
            return 8  # 普通股票高并发
    
    def _get_retry_strategy(self, priority: StockPriority) -> Dict[str, int]:
        """获取重试策略"""
        if priority == StockPriority.P0_CRITICAL:
            return {'max_retries': 5, 'retry_delay': 1}  # 高优先级多重试
        else:
            return {'max_retries': 3, 'retry_delay': 2}  # 普通股票标准重试
    
    def _get_optimal_data_types(self, phase: CallAuctionPhase) -> List[str]:
        """获取最优数据类型"""
        if phase in [CallAuctionPhase.CRITICAL_PERIOD, CallAuctionPhase.AFTERNOON_AUCTION]:
            return ['realtime', 'fund_flow']  # 集合竞价期间重点关注实时数据
        else:
            return ['all']  # 其他时间下载所有类型数据
    
    def _get_phase_description(self, phase: CallAuctionPhase) -> str:
        """获取阶段描述"""
        descriptions = {
            CallAuctionPhase.STANDARD_PERIOD: "标准监控期（9:15-9:19，10秒频率）",
            CallAuctionPhase.CRITICAL_PERIOD: "🔥关键期超高频（9:19-9:20，1秒频率）",
            CallAuctionPhase.HIGH_FREQ_PERIOD: "高频监控期（9:20-9:25，3秒频率）",
            CallAuctionPhase.AFTERNOON_AUCTION: "🌅午后集合竞价（14:57-15:00，2秒频率）",
            CallAuctionPhase.INACTIVE: "非集合竞价时段"
        }
        
        return descriptions[phase]
    
    def get_time_ranges(self) -> Dict[str, Tuple[str, str]]:
        """获取所有时间段范围"""
        tc = self.config.time_config
        return {
            'morning_standard': (
                tc.morning_standard_start.strftime('%H:%M'),
                tc.morning_standard_end.strftime('%H:%M')
            ),
            'morning_critical': (
                tc.morning_critical_start.strftime('%H:%M'),
                tc.morning_critical_end.strftime('%H:%M')
            ),
            'morning_high_freq': (
                tc.morning_high_freq_start.strftime('%H:%M'),
                tc.morning_high_freq_end.strftime('%H:%M')
            ),
            'afternoon_auction': (
                tc.afternoon_auction_start.strftime('%H:%M'),
                tc.afternoon_auction_end.strftime('%H:%M')
            )
        }
    
    def validate_config(self) -> bool:
        """验证配置的有效性"""
        try:
            tc = self.config.time_config
            
            # 检查早盘时间顺序
            if not (tc.morning_standard_start < tc.morning_standard_end):
                return False
            
            if not (tc.morning_critical_start < tc.morning_critical_end):
                return False
                
            if not (tc.morning_high_freq_start < tc.morning_high_freq_end):
                return False
            
            # 检查午后时间顺序
            if not (tc.afternoon_auction_start < tc.afternoon_auction_end):
                return False
            
            # 检查时间段连续性
            if tc.morning_standard_end != tc.morning_critical_start:
                return False
                
            if tc.morning_critical_end != tc.morning_high_freq_start:
                return False
            
            # 检查频率合理性
            if not (0 < tc.critical_frequency <= 3):
                return False
                
            if not (1 <= tc.high_freq_frequency <= 10):
                return False
                
            if not (5 <= tc.standard_frequency <= 30):
                return False
                
            if not (1 <= tc.afternoon_frequency <= 5):
                return False
            
            return True
            
        except Exception:
            return False

# 全局配置管理器实例
call_auction_config = CallAuctionConfigManager()

# 便捷函数
def get_current_auction_phase() -> CallAuctionPhase:
    """获取当前集合竞价阶段"""
    return call_auction_config.get_current_phase()

def get_current_auction_frequency() -> int:
    """获取当前集合竞价监控频率"""
    return call_auction_config.get_current_frequency()

def get_download_strategy(stock_pool: str) -> Dict[str, Any]:
    """获取股票池下载策略"""
    return call_auction_config.get_download_strategy(stock_pool)

def is_auction_time() -> bool:
    """检查是否为集合竞价时间"""
    return call_auction_config.is_auction_time()

def is_critical_period() -> bool:
    """检查是否为关键期"""
    return call_auction_config.is_critical_period()

def get_auction_phase_info() -> Dict[str, Any]:
    """获取集合竞价阶段详细信息"""
    return call_auction_config.get_phase_info()

def get_optimal_frequency(stock_pool: str) -> int:
    """获取最优下载频率"""
    return call_auction_config.get_optimal_frequency(stock_pool)

if __name__ == "__main__":
    # 测试配置管理器
    import json
    config_mgr = CallAuctionConfigManager()
    
    print("=== 集合竞价配置测试 ===")
    print(f"配置验证: {config_mgr.validate_config()}")
    print(f"当前阶段信息: {json.dumps(config_mgr.get_phase_info(), indent=2, ensure_ascii=False)}")
    print(f"时间段范围: {json.dumps(config_mgr.get_time_ranges(), indent=2, ensure_ascii=False)}")
    
    # 测试不同股票池的下载策略
    stock_pools = ['active', 'tech', 'large_cap', 'test']
    print("\n=== 股票池下载策略测试 ===")
    for pool in stock_pools:
        strategy = config_mgr.get_download_strategy(pool)
        print(f"\n{pool}股票池策略:")
        print(json.dumps(strategy, indent=2, ensure_ascii=False))