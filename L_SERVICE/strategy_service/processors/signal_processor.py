"""
信号处理器实现

提供交易信号的处理和验证功能：
1. 信号格式验证和标准化
2. 信号过滤和风险控制
3. 信号聚合和冲突解决
4. 信号增强和优化
"""

import logging
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from decimal import Decimal

from L_SERVICE.strategy_service.models.strategy_models import TradingSignal, SignalType
from L_SERVICE.strategy_service.interfaces.strategy_interface import ISignalProcessor


class BaseSignalProcessor(ISignalProcessor):
    """基础信号处理器"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(f"{__name__}.BaseSignalProcessor")
        
        # 处理配置
        self.min_confidence = config.get('min_confidence', 0.5)
        self.min_strength = config.get('min_strength', 0.3)
        self.signal_timeout_minutes = config.get('signal_timeout_minutes', 30)
    
    async def process_signal(self, signal: TradingSignal) -> TradingSignal:
        """处理交易信号"""
        try:
            # 基础验证
            if not await self.validate_signal(signal):
                raise ValueError("Signal validation failed")
            
            # 标准化信号
            signal = await self._normalize_signal(signal)
            
            # 增强信号信息
            signal = await self._enhance_signal(signal)
            
            return signal
            
        except Exception as e:
            self.logger.error(f"Signal processing failed: {e}")
            raise
    
    async def validate_signal(self, signal: TradingSignal) -> bool:
        """验证信号有效性"""
        try:
            # 基础字段检查
            if not signal.strategy_id or not signal.symbol:
                return False
            
            # 置信度检查
            if signal.confidence < self.min_confidence:
                return False
            
            # 强度检查
            if signal.strength < self.min_strength:
                return False
            
            # 信号类型检查
            if signal.signal_type not in [SignalType.BUY, SignalType.SELL, SignalType.HOLD, SignalType.CLOSE]:
                return False
            
            # 时效性检查
            if signal.valid_until and datetime.now() > signal.valid_until:
                return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Signal validation error: {e}")
            return False
    
    async def _normalize_signal(self, signal: TradingSignal) -> TradingSignal:
        """标准化信号"""
        # 标准化股票代码格式
        if '.' not in signal.symbol:
            # 简化处理：假设6位数字为上交所
            if len(signal.symbol) == 6 and signal.symbol.isdigit():
                if signal.symbol.startswith('6'):
                    signal.symbol = f"{signal.symbol}.SH"
                else:
                    signal.symbol = f"{signal.symbol}.SZ"
        
        # 设置默认有效期
        if not signal.valid_until:
            signal.valid_until = signal.signal_time + timedelta(minutes=self.signal_timeout_minutes)
        
        # 标准化数值范围
        signal.confidence = max(0, min(1, signal.confidence))
        signal.strength = max(0, min(1, signal.strength))
        
        return signal
    
    async def _enhance_signal(self, signal: TradingSignal) -> TradingSignal:
        """增强信号信息"""
        # 计算风险收益比
        if signal.expected_return and signal.expected_risk and signal.expected_risk > 0:
            risk_reward_ratio = abs(signal.expected_return / signal.expected_risk)
            signal.trigger_conditions = signal.trigger_conditions or {}
            signal.trigger_conditions['risk_reward_ratio'] = float(risk_reward_ratio)
        
        return signal


class RiskFilterProcessor(ISignalProcessor):
    """风险过滤处理器"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(f"{__name__}.RiskFilterProcessor")
        
        # 风险控制参数
        self.max_position_size = config.get('max_position_size', 0.1)
        self.max_daily_trades = config.get('max_daily_trades', 10)
        self.min_price_range = config.get('min_price_range', 1.0)  # 最小股价
        
        # 交易计数
        self._daily_trade_count = 0
        self._last_reset_date = datetime.now().date()
    
    async def process_signal(self, signal: TradingSignal) -> TradingSignal:
        """风险过滤处理"""
        # 重置日交易计数
        current_date = datetime.now().date()
        if current_date > self._last_reset_date:
            self._daily_trade_count = 0
            self._last_reset_date = current_date
        
        # 检查日交易限制
        if self._daily_trade_count >= self.max_daily_trades:
            raise ValueError("Exceeded daily trading limit")
        
        # 限制仓位大小
        if signal.position_size and signal.position_size > self.max_position_size:
            signal.position_size = Decimal(str(self.max_position_size))
        
        # 检查股价范围
        if signal.suggested_price and signal.suggested_price < self.min_price_range:
            raise ValueError(f"Stock price too low: {signal.suggested_price}")
        
        self._daily_trade_count += 1
        return signal
    
    async def validate_signal(self, signal: TradingSignal) -> bool:
        """验证信号风险"""
        return True


class SignalAggregator(ISignalProcessor):
    """信号聚合处理器"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(f"{__name__}.SignalAggregator")
        
        # 聚合配置
        self.aggregation_window_minutes = config.get('aggregation_window_minutes', 5)
        self.min_signals_for_aggregation = config.get('min_signals_for_aggregation', 2)
        
        # 信号缓冲区
        self._signal_buffer: List[TradingSignal] = []
    
    async def process_signal(self, signal: TradingSignal) -> TradingSignal:
        """聚合处理信号"""
        # 添加到缓冲区
        self._signal_buffer.append(signal)
        
        # 清理过期信号
        await self._cleanup_expired_signals()
        
        # 检查是否需要聚合
        similar_signals = await self._find_similar_signals(signal)
        
        if len(similar_signals) >= self.min_signals_for_aggregation:
            return await self._aggregate_signals(similar_signals)
        
        return signal
    
    async def validate_signal(self, signal: TradingSignal) -> bool:
        """验证聚合信号"""
        return True
    
    async def _cleanup_expired_signals(self) -> None:
        """清理过期信号"""
        cutoff_time = datetime.now() - timedelta(minutes=self.aggregation_window_minutes)
        self._signal_buffer = [s for s in self._signal_buffer if s.signal_time >= cutoff_time]
    
    async def _find_similar_signals(self, signal: TradingSignal) -> List[TradingSignal]:
        """查找相似信号"""
        similar = []
        
        for buffered_signal in self._signal_buffer:
            if (buffered_signal.symbol == signal.symbol and 
                buffered_signal.signal_type == signal.signal_type):
                similar.append(buffered_signal)
        
        return similar
    
    async def _aggregate_signals(self, signals: List[TradingSignal]) -> TradingSignal:
        """聚合信号"""
        # 使用第一个信号作为基础
        base_signal = signals[0]
        
        # 聚合置信度和强度
        avg_confidence = sum(s.confidence for s in signals) / len(signals)
        avg_strength = sum(s.strength for s in signals) / len(signals)
        
        # 聚合建议仓位
        if all(s.position_size for s in signals):
            avg_position = sum(s.position_size for s in signals) / len(signals)
            base_signal.position_size = avg_position
        
        base_signal.confidence = avg_confidence
        base_signal.strength = avg_strength
        
        # 更新触发条件
        base_signal.trigger_conditions = base_signal.trigger_conditions or {}
        base_signal.trigger_conditions['aggregated_from'] = len(signals)
        base_signal.trigger_conditions['aggregation_window'] = self.aggregation_window_minutes
        
        return base_signal


class SignalProcessorPipeline:
    """信号处理流水线"""
    
    def __init__(self, processors: List[ISignalProcessor]):
        self.processors = processors
        self.logger = logging.getLogger(f"{__name__}.SignalProcessorPipeline")
    
    async def process_signal(self, signal: TradingSignal) -> Optional[TradingSignal]:
        """通过流水线处理信号"""
        current_signal = signal
        
        for processor in self.processors:
            try:
                current_signal = await processor.process_signal(current_signal)
                
                # 如果处理器拒绝了信号
                if not await processor.validate_signal(current_signal):
                    self.logger.debug(f"Signal rejected by {processor.__class__.__name__}")
                    return None
                    
            except Exception as e:
                self.logger.error(f"Signal processing failed at {processor.__class__.__name__}: {e}")
                return None
        
        return current_signal
    
    async def process_signals_batch(self, signals: List[TradingSignal]) -> List[TradingSignal]:
        """批量处理信号"""
        processed_signals = []
        
        for signal in signals:
            processed = await self.process_signal(signal)
            if processed:
                processed_signals.append(processed)
        
        return processed_signals


class SignalProcessorFactory:
    """信号处理器工厂"""
    
    @staticmethod
    def create_default_pipeline(config: Dict[str, Any]) -> SignalProcessorPipeline:
        """创建默认处理流水线"""
        processors = [
            BaseSignalProcessor(config.get('base_processor', {})),
            RiskFilterProcessor(config.get('risk_filter', {})),
            SignalAggregator(config.get('aggregator', {}))
        ]
        
        return SignalProcessorPipeline(processors)
    
    @staticmethod
    def create_custom_pipeline(processor_configs: List[Dict[str, Any]]) -> SignalProcessorPipeline:
        """创建自定义处理流水线"""
        processors = []
        
        for config in processor_configs:
            processor_type = config.get('type')
            
            if processor_type == 'base':
                processors.append(BaseSignalProcessor(config))
            elif processor_type == 'risk_filter':
                processors.append(RiskFilterProcessor(config))
            elif processor_type == 'aggregator':
                processors.append(SignalAggregator(config))
        
        return SignalProcessorPipeline(processors)