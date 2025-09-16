"""
数据质量处理器

提供市场数据质量监控和验证功能：
1. 实时数据质量检查
2. 历史数据完整性验证
3. 数据异常检测和处理
4. 质量指标计算和报告
"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from decimal import Decimal

from L_SERVICE.market_data_service.models.market_models import OHLCV, MarketDataRequest, DataQualityMetrics
from L_SERVICE.market_data_service.models.realtime_models import TickData


class DataQualityProcessor:
    """数据质量处理器"""
    
    def __init__(self):
        self.logger = logging.getLogger(f"{__name__}.DataQualityProcessor")
        
        # 质量检查配置
        self.price_change_threshold = 0.2  # 20%异常价格变动阈值
        self.volume_spike_threshold = 10.0  # 成交量异常倍数
        self.missing_data_threshold = 0.05  # 5%缺失数据阈值
    
    async def initialize(self) -> None:
        """初始化质量处理器"""
        self.logger.info("Data quality processor initialized")
    
    async def validate_real_time_data(self, data: Dict[str, TickData]) -> DataQualityMetrics:
        """验证实时数据质量"""
        total_records = len(data)
        valid_records = 0
        invalid_records = 0
        outlier_count = 0
        
        for symbol, tick_data in data.items():
            try:
                # 基础数据验证
                if self._validate_tick_data_basic(tick_data):
                    # 异常检测
                    if self._detect_price_outlier(tick_data):
                        outlier_count += 1
                    
                    if self._detect_volume_spike(tick_data):
                        outlier_count += 1
                    
                    valid_records += 1
                else:
                    invalid_records += 1
                    
            except Exception as e:
                self.logger.warning(f"Validation error for {symbol}: {e}")
                invalid_records += 1
        
        # 计算质量分数
        completeness_score = valid_records / total_records if total_records > 0 else 0
        accuracy_score = 1.0 - (outlier_count / total_records) if total_records > 0 else 0
        timeliness_score = self._calculate_timeliness_score(data)
        
        return DataQualityMetrics(
            total_records=total_records,
            valid_records=valid_records,
            invalid_records=invalid_records,
            completeness_score=completeness_score,
            accuracy_score=accuracy_score,
            timeliness_score=timeliness_score,
            consistency_score=1.0,  # 实时数据一致性默认为1
            outlier_count=outlier_count
        )
    
    async def validate_historical_data(self, data: List[OHLCV], 
                                     request: MarketDataRequest) -> DataQualityMetrics:
        """验证历史数据质量"""
        total_records = len(data)
        valid_records = 0
        invalid_records = 0
        missing_records = 0
        outlier_count = 0
        duplicate_count = 0
        
        # 检查数据完整性
        expected_records = self._calculate_expected_records(request)
        if expected_records > total_records:
            missing_records = expected_records - total_records
        
        # 检查重复数据
        seen_timestamps = set()
        for record in data:
            if record.timestamp in seen_timestamps:
                duplicate_count += 1
            seen_timestamps.add(record.timestamp)
        
        # 验证每条记录
        for i, record in enumerate(data):
            try:
                if self._validate_ohlcv_basic(record):
                    # 价格关系验证
                    if not self._validate_price_relationships(record):
                        invalid_records += 1
                        continue
                    
                    # 异常检测
                    if i > 0 and self._detect_price_gap(data[i-1], record):
                        outlier_count += 1
                    
                    valid_records += 1
                else:
                    invalid_records += 1
                    
            except Exception as e:
                self.logger.warning(f"Validation error for record {i}: {e}")
                invalid_records += 1
        
        # 计算质量分数
        completeness_score = 1.0 - (missing_records / expected_records) if expected_records > 0 else 1.0
        accuracy_score = valid_records / total_records if total_records > 0 else 0
        consistency_score = 1.0 - (duplicate_count / total_records) if total_records > 0 else 1.0
        
        return DataQualityMetrics(
            total_records=total_records,
            valid_records=valid_records,
            invalid_records=invalid_records,
            missing_records=missing_records,
            completeness_score=completeness_score,
            accuracy_score=accuracy_score,
            timeliness_score=1.0,  # 历史数据及时性默认为1
            consistency_score=consistency_score,
            outlier_count=outlier_count,
            duplicate_count=duplicate_count,
            data_start_time=data[0].timestamp if data else None,
            data_end_time=data[-1].timestamp if data else None
        )
    
    def _validate_tick_data_basic(self, tick_data: TickData) -> bool:
        """Tick数据基础验证"""
        try:
            # 价格必须为正数
            if any(price <= 0 for price in [
                tick_data.last_price, tick_data.open_price,
                tick_data.high_price, tick_data.low_price,
                tick_data.bid_price_1, tick_data.ask_price_1
            ]):
                return False
            
            # 成交量必须为非负数
            if tick_data.volume < 0 or tick_data.amount < 0:
                return False
            
            # 买卖价关系检查
            if tick_data.bid_price_1 > tick_data.ask_price_1:
                return False
            
            return True
            
        except Exception:
            return False
    
    def _validate_ohlcv_basic(self, ohlcv: OHLCV) -> bool:
        """OHLCV数据基础验证"""
        try:
            # 价格必须为正数
            if any(price <= 0 for price in [ohlcv.open, ohlcv.high, ohlcv.low, ohlcv.close]):
                return False
            
            # 成交量必须为非负数
            if ohlcv.volume < 0:
                return False
            
            return True
            
        except Exception:
            return False
    
    def _validate_price_relationships(self, ohlcv: OHLCV) -> bool:
        """验证OHLCV价格关系"""
        try:
            # 最高价必须是四个价格中的最高值
            if ohlcv.high < max(ohlcv.open, ohlcv.low, ohlcv.close):
                return False
            
            # 最低价必须是四个价格中的最低值
            if ohlcv.low > min(ohlcv.open, ohlcv.high, ohlcv.close):
                return False
            
            return True
            
        except Exception:
            return False
    
    def _detect_price_outlier(self, tick_data: TickData) -> bool:
        """检测价格异常"""
        try:
            # 计算价格变动幅度
            price_change = abs(tick_data.last_price - tick_data.prev_close) / tick_data.prev_close
            return price_change > self.price_change_threshold
            
        except Exception:
            return False
    
    def _detect_volume_spike(self, tick_data: TickData) -> bool:
        """检测成交量异常"""
        # 简化实现：实际需要历史成交量数据比较
        return False
    
    def _detect_price_gap(self, prev_record: OHLCV, current_record: OHLCV) -> bool:
        """检测价格跳空"""
        try:
            price_change = abs(current_record.open - prev_record.close) / prev_record.close
            return price_change > self.price_change_threshold
            
        except Exception:
            return False
    
    def _calculate_timeliness_score(self, data: Dict[str, TickData]) -> float:
        """计算数据及时性分数"""
        if not data:
            return 0.0
        
        now = datetime.now()
        delays = []
        
        for tick_data in data.values():
            delay = (now - tick_data.timestamp).total_seconds()
            delays.append(delay)
        
        avg_delay = sum(delays) / len(delays)
        
        # 延迟越小分数越高
        if avg_delay <= 1:
            return 1.0
        elif avg_delay <= 10:
            return 0.9
        elif avg_delay <= 60:
            return 0.7
        else:
            return 0.5
    
    def _calculate_expected_records(self, request: MarketDataRequest) -> int:
        """计算预期记录数"""
        if not request.start_date or not request.end_date:
            return 0
        
        start = datetime.strptime(request.start_date, '%Y-%m-%d')
        end = datetime.strptime(request.end_date, '%Y-%m-%d')
        days = (end - start).days + 1
        
        # 假设每年有约250个交易日
        trading_days = int(days * 250 / 365)
        
        return trading_days * len(request.symbols)