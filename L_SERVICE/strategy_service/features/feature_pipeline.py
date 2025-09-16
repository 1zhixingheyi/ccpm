"""
特征工程管道系统
================

高效的特征工程管道，支持实时特征计算和缓存优化

核心功能:
- 多维度技术指标计算
- 特征缓存和持久化
- 流式特征更新
- 特征质量监控
- 自动特征选择

作者: 量化策略开发团队
版本: v1.0
创建时间: 2025-08-31
"""

import asyncio
import time
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Set, Any, Callable, Union, Tuple
from dataclasses import dataclass, field
from enum import Enum
import logging
from collections import deque, defaultdict
from functools import lru_cache
import hashlib
import pickle
from abc import ABC, abstractmethod

from shared.models.data_models import MarketData, DataResponse, TimeSeriesData
from shared.models.strategy_models import FeatureConfig, FeatureData
from shared.utils.cache import CacheManager
from shared.utils.monitoring import PerformanceMonitor
from shared.utils.exceptions import FeatureEngineError, DataQualityError


class FeatureType(Enum):
    """特征类型"""
    TECHNICAL_INDICATOR = "technical_indicator"  # 技术指标
    PRICE_PATTERN = "price_pattern"              # 价格模式
    VOLUME_PROFILE = "volume_profile"            # 成交量分析
    VOLATILITY = "volatility"                    # 波动率
    MOMENTUM = "momentum"                        # 动量
    STATISTICAL = "statistical"                 # 统计特征
    CROSS_SECTIONAL = "cross_sectional"         # 截面特征
    TIME_SERIES = "time_series"                 # 时间序列特征


class FeaturePriority(Enum):
    """特征计算优先级"""
    CRITICAL = 1    # 关键特征，立即计算
    HIGH = 2       # 高优先级，快速计算
    NORMAL = 3     # 正常优先级
    LOW = 4        # 低优先级，延后计算


@dataclass
class FeatureDefinition:
    """特征定义"""
    name: str
    feature_type: FeatureType
    priority: FeaturePriority
    dependencies: List[str] = field(default_factory=list)
    parameters: Dict[str, Any] = field(default_factory=dict)
    cache_ttl_seconds: int = 300  # 缓存生存时间
    is_streaming: bool = True     # 是否支持流式计算
    description: str = ""
    calculator: Optional[Callable] = None


@dataclass
class FeatureValue:
    """特征值"""
    name: str
    value: Union[float, int, np.ndarray, pd.Series]
    timestamp: float
    confidence: float = 1.0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class FeaturePipelineConfig:
    """特征管道配置"""
    max_cache_size: int = 10000
    default_cache_ttl: int = 300
    enable_streaming: bool = True
    parallel_workers: int = 4
    quality_threshold: float = 0.8
    auto_feature_selection: bool = True
    feature_importance_window: int = 100


class FeatureCalculator(ABC):
    """特征计算器基类"""
    
    def __init__(self, name: str, parameters: Dict[str, Any] = None):
        self.name = name
        self.parameters = parameters or {}
        self.logger = logging.getLogger(f"{__name__}.{name}")
    
    @abstractmethod
    async def calculate(self, data: MarketData, **kwargs) -> FeatureValue:
        """计算特征值"""
        pass
    
    def get_dependencies(self) -> List[str]:
        """获取依赖的数据字段"""
        return []
    
    def validate_data(self, data: MarketData) -> bool:
        """验证输入数据"""
        return data is not None


class TechnicalIndicatorCalculator(FeatureCalculator):
    """技术指标计算器"""
    
    def __init__(self, indicator_name: str, parameters: Dict[str, Any] = None):
        super().__init__(f"tech_{indicator_name}", parameters)
        self.indicator_name = indicator_name
    
    async def calculate(self, data: MarketData, **kwargs) -> FeatureValue:
        """计算技术指标"""
        if not self.validate_data(data):
            raise DataQualityError(f"数据质量不符合要求: {self.name}")
        
        try:
            if self.indicator_name == "sma":
                value = await self._calculate_sma(data)
            elif self.indicator_name == "ema":
                value = await self._calculate_ema(data)
            elif self.indicator_name == "rsi":
                value = await self._calculate_rsi(data)
            elif self.indicator_name == "macd":
                value = await self._calculate_macd(data)
            elif self.indicator_name == "bollinger":
                value = await self._calculate_bollinger(data)
            elif self.indicator_name == "kdj":
                value = await self._calculate_kdj(data)
            else:
                raise FeatureEngineError(f"不支持的技术指标: {self.indicator_name}")
            
            return FeatureValue(
                name=self.name,
                value=value,
                timestamp=time.time(),
                confidence=self._calculate_confidence(data, value)
            )
            
        except Exception as e:
            self.logger.error(f"技术指标计算失败 {self.name}: {e}")
            raise FeatureEngineError(f"技术指标计算失败: {e}")
    
    async def _calculate_sma(self, data: MarketData) -> float:
        """计算简单移动平均"""
        period = self.parameters.get("period", 20)
        prices = data.get_price_series("close")
        if len(prices) < period:
            return np.nan
        return float(np.mean(prices[-period:]))
    
    async def _calculate_ema(self, data: MarketData) -> float:
        """计算指数移动平均"""
        period = self.parameters.get("period", 20)
        prices = data.get_price_series("close")
        if len(prices) < period:
            return np.nan
        
        # EMA计算
        alpha = 2.0 / (period + 1)
        ema = prices[0]
        for price in prices[1:]:
            ema = alpha * price + (1 - alpha) * ema
        
        return float(ema)
    
    async def _calculate_rsi(self, data: MarketData) -> float:
        """计算RSI相对强弱指标"""
        period = self.parameters.get("period", 14)
        prices = data.get_price_series("close")
        if len(prices) < period + 1:
            return np.nan
        
        # 计算价格变化
        price_changes = np.diff(prices)
        gains = np.where(price_changes > 0, price_changes, 0)
        losses = np.where(price_changes < 0, -price_changes, 0)
        
        # 计算平均涨跌
        avg_gain = np.mean(gains[-period:])
        avg_loss = np.mean(losses[-period:])
        
        if avg_loss == 0:
            return 100.0
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        
        return float(rsi)
    
    async def _calculate_macd(self, data: MarketData) -> Dict[str, float]:
        """计算MACD指标"""
        fast_period = self.parameters.get("fast_period", 12)
        slow_period = self.parameters.get("slow_period", 26)
        signal_period = self.parameters.get("signal_period", 9)
        
        prices = data.get_price_series("close")
        if len(prices) < slow_period:
            return {"macd": np.nan, "signal": np.nan, "histogram": np.nan}
        
        # 计算快慢EMA
        fast_ema = self._ema(prices, fast_period)
        slow_ema = self._ema(prices, slow_period)
        
        # MACD线
        macd_line = fast_ema - slow_ema
        
        # 信号线 (MACD的EMA)
        signal_line = self._ema([macd_line], signal_period)
        
        # 柱状图
        histogram = macd_line - signal_line
        
        return {
            "macd": float(macd_line),
            "signal": float(signal_line),
            "histogram": float(histogram)
        }
    
    async def _calculate_bollinger(self, data: MarketData) -> Dict[str, float]:
        """计算布林带"""
        period = self.parameters.get("period", 20)
        std_dev = self.parameters.get("std_dev", 2.0)
        
        prices = data.get_price_series("close")
        if len(prices) < period:
            return {"upper": np.nan, "middle": np.nan, "lower": np.nan}
        
        # 中轨 (SMA)
        middle = np.mean(prices[-period:])
        
        # 标准差
        std = np.std(prices[-period:])
        
        # 上下轨
        upper = middle + std_dev * std
        lower = middle - std_dev * std
        
        return {
            "upper": float(upper),
            "middle": float(middle),
            "lower": float(lower)
        }
    
    async def _calculate_kdj(self, data: MarketData) -> Dict[str, float]:
        """计算KDJ指标"""
        period = self.parameters.get("period", 9)
        k_period = self.parameters.get("k_period", 3)
        d_period = self.parameters.get("d_period", 3)
        
        high_prices = data.get_price_series("high")
        low_prices = data.get_price_series("low")
        close_prices = data.get_price_series("close")
        
        if len(high_prices) < period:
            return {"k": np.nan, "d": np.nan, "j": np.nan}
        
        # RSV计算
        highest = np.max(high_prices[-period:])
        lowest = np.min(low_prices[-period:])
        current_close = close_prices[-1]
        
        if highest == lowest:
            rsv = 50
        else:
            rsv = (current_close - lowest) / (highest - lowest) * 100
        
        # K值和D值计算 (简化处理)
        k = rsv  # 实际应该使用前一期的K值
        d = rsv  # 实际应该使用前一期的D值
        j = 3 * k - 2 * d
        
        return {"k": float(k), "d": float(d), "j": float(j)}
    
    def _ema(self, data: List[float], period: int) -> float:
        """计算EMA辅助方法"""
        if len(data) < period:
            return np.nan
        
        alpha = 2.0 / (period + 1)
        ema = data[0]
        for value in data[1:]:
            ema = alpha * value + (1 - alpha) * ema
        
        return ema
    
    def _calculate_confidence(self, data: MarketData, value: Union[float, Dict]) -> float:
        """计算特征置信度"""
        # 基于数据质量和计算稳定性评估置信度
        if isinstance(value, dict):
            if any(np.isnan(v) if isinstance(v, (int, float)) else False for v in value.values()):
                return 0.0
        elif isinstance(value, (int, float)) and np.isnan(value):
            return 0.0
        
        # 基于数据长度和质量评估置信度
        price_series = data.get_price_series("close")
        data_quality_score = min(1.0, len(price_series) / 100)  # 数据量评分
        
        return data_quality_score


class StatisticalFeatureCalculator(FeatureCalculator):
    """统计特征计算器"""
    
    async def calculate(self, data: MarketData, **kwargs) -> FeatureValue:
        """计算统计特征"""
        feature_name = self.parameters.get("feature", "volatility")
        
        if feature_name == "volatility":
            value = await self._calculate_volatility(data)
        elif feature_name == "skewness":
            value = await self._calculate_skewness(data)
        elif feature_name == "kurtosis":
            value = await self._calculate_kurtosis(data)
        elif feature_name == "correlation":
            value = await self._calculate_correlation(data)
        else:
            raise FeatureEngineError(f"不支持的统计特征: {feature_name}")
        
        return FeatureValue(
            name=self.name,
            value=value,
            timestamp=time.time(),
            confidence=0.9  # 统计特征通常置信度较高
        )
    
    async def _calculate_volatility(self, data: MarketData) -> float:
        """计算价格波动率"""
        period = self.parameters.get("period", 20)
        prices = data.get_price_series("close")
        
        if len(prices) < period:
            return np.nan
        
        # 计算对数收益率
        returns = np.log(np.array(prices[1:]) / np.array(prices[:-1]))
        
        # 年化波动率
        volatility = np.std(returns[-period:]) * np.sqrt(252)
        
        return float(volatility)
    
    async def _calculate_skewness(self, data: MarketData) -> float:
        """计算收益率偏度"""
        period = self.parameters.get("period", 60)
        prices = data.get_price_series("close")
        
        if len(prices) < period:
            return np.nan
        
        returns = np.log(np.array(prices[1:]) / np.array(prices[:-1]))
        recent_returns = returns[-period:]
        
        mean = np.mean(recent_returns)
        std = np.std(recent_returns)
        
        if std == 0:
            return 0.0
        
        skewness = np.mean(((recent_returns - mean) / std) ** 3)
        
        return float(skewness)
    
    async def _calculate_kurtosis(self, data: MarketData) -> float:
        """计算收益率峰度"""
        period = self.parameters.get("period", 60)
        prices = data.get_price_series("close")
        
        if len(prices) < period:
            return np.nan
        
        returns = np.log(np.array(prices[1:]) / np.array(prices[:-1]))
        recent_returns = returns[-period:]
        
        mean = np.mean(recent_returns)
        std = np.std(recent_returns)
        
        if std == 0:
            return 3.0  # 正态分布的峰度
        
        kurtosis = np.mean(((recent_returns - mean) / std) ** 4)
        
        return float(kurtosis)
    
    async def _calculate_correlation(self, data: MarketData) -> float:
        """计算与市场指数的相关性"""
        # 这里简化处理，实际需要获取市场指数数据
        period = self.parameters.get("period", 60)
        prices = data.get_price_series("close")
        
        if len(prices) < period:
            return np.nan
        
        # 简化：返回与自身价格趋势的相关性
        returns = np.log(np.array(prices[1:]) / np.array(prices[:-1]))
        if len(returns) < 2:
            return 0.0
        
        # 计算价格与时间的相关性 (趋势性)
        time_series = np.arange(len(returns[-period:]))
        correlation = np.corrcoef(returns[-period:], time_series)[0, 1]
        
        return float(correlation) if not np.isnan(correlation) else 0.0


class FeaturePipeline:
    """特征工程管道"""
    
    def __init__(self, config: FeaturePipelineConfig = None):
        """初始化特征管道"""
        self.config = config or FeaturePipelineConfig()
        self.logger = logging.getLogger(__name__)
        
        # 特征定义注册表
        self._feature_definitions: Dict[str, FeatureDefinition] = {}
        self._feature_calculators: Dict[str, FeatureCalculator] = {}
        
        # 缓存管理
        self._cache_manager = CacheManager(max_size=self.config.max_cache_size)
        self._feature_cache: Dict[str, FeatureValue] = {}
        
        # 执行状态
        self._running = False
        self._executor_pool = asyncio.Semaphore(self.config.parallel_workers)
        
        # 性能监控
        self._performance_monitor = PerformanceMonitor()
        self._computation_stats = {
            "total_computed": 0,
            "cache_hits": 0,
            "cache_misses": 0,
            "average_computation_time": 0.0
        }
        
        # 特征质量监控
        self._feature_quality_scores: Dict[str, deque] = defaultdict(
            lambda: deque(maxlen=100)
        )
        
        # 初始化内置特征
        self._register_builtin_features()
    
    def _register_builtin_features(self) -> None:
        """注册内置特征"""
        # 技术指标特征
        tech_indicators = [
            ("sma_5", {"period": 5}),
            ("sma_20", {"period": 20}),
            ("sma_60", {"period": 60}),
            ("ema_12", {"period": 12}),
            ("ema_26", {"period": 26}),
            ("rsi_14", {"period": 14}),
            ("macd_default", {"fast_period": 12, "slow_period": 26, "signal_period": 9}),
            ("bollinger_20", {"period": 20, "std_dev": 2.0}),
            ("kdj_9", {"period": 9})
        ]
        
        for indicator, params in tech_indicators:
            indicator_type = indicator.split("_")[0]
            definition = FeatureDefinition(
                name=f"tech_{indicator}",
                feature_type=FeatureType.TECHNICAL_INDICATOR,
                priority=FeaturePriority.HIGH,
                parameters=params,
                description=f"技术指标: {indicator}"
            )
            calculator = TechnicalIndicatorCalculator(indicator_type, params)
            self.register_feature(definition, calculator)
        
        # 统计特征
        statistical_features = [
            ("volatility_20", {"feature": "volatility", "period": 20}),
            ("volatility_60", {"feature": "volatility", "period": 60}),
            ("skewness_60", {"feature": "skewness", "period": 60}),
            ("kurtosis_60", {"feature": "kurtosis", "period": 60}),
            ("correlation_60", {"feature": "correlation", "period": 60})
        ]
        
        for feature, params in statistical_features:
            definition = FeatureDefinition(
                name=f"stat_{feature}",
                feature_type=FeatureType.STATISTICAL,
                priority=FeaturePriority.NORMAL,
                parameters=params,
                description=f"统计特征: {feature}"
            )
            calculator = StatisticalFeatureCalculator(f"stat_{feature}", params)
            self.register_feature(definition, calculator)
    
    def register_feature(
        self, 
        definition: FeatureDefinition, 
        calculator: FeatureCalculator
    ) -> None:
        """注册特征"""
        self._feature_definitions[definition.name] = definition
        self._feature_calculators[definition.name] = calculator
        
        self.logger.debug(f"已注册特征: {definition.name}")
    
    async def compute_features(
        self, 
        data: MarketData, 
        feature_names: Optional[List[str]] = None
    ) -> Dict[str, FeatureValue]:
        """计算特征"""
        if feature_names is None:
            feature_names = list(self._feature_definitions.keys())
        
        # 检查缓存
        results = {}
        compute_list = []
        
        for name in feature_names:
            cached_value = await self._get_cached_feature(name, data)
            if cached_value is not None:
                results[name] = cached_value
                self._computation_stats["cache_hits"] += 1
            else:
                compute_list.append(name)
                self._computation_stats["cache_misses"] += 1
        
        # 并行计算未缓存的特征
        if compute_list:
            computed_features = await self._compute_features_parallel(data, compute_list)
            results.update(computed_features)
        
        # 更新统计信息
        self._computation_stats["total_computed"] += len(feature_names)
        
        return results
    
    async def compute_streaming_features(
        self, 
        data_stream: MarketData,
        feature_names: Optional[List[str]] = None
    ) -> Dict[str, FeatureValue]:
        """流式计算特征 (优化版本)"""
        if feature_names is None:
            # 只计算支持流式计算的特征
            feature_names = [
                name for name, definition in self._feature_definitions.items()
                if definition.is_streaming
            ]
        
        return await self.compute_features(data_stream, feature_names)
    
    async def _compute_features_parallel(
        self, 
        data: MarketData, 
        feature_names: List[str]
    ) -> Dict[str, FeatureValue]:
        """并行计算特征"""
        async def compute_single_feature(name: str) -> Tuple[str, Optional[FeatureValue]]:
            async with self._executor_pool:
                try:
                    start_time = time.time()
                    
                    if name not in self._feature_calculators:
                        self.logger.warning(f"特征计算器不存在: {name}")
                        return name, None
                    
                    calculator = self._feature_calculators[name]
                    feature_value = await calculator.calculate(data)
                    
                    # 更新计算时间统计
                    computation_time = (time.time() - start_time) * 1000
                    self._update_computation_time(computation_time)
                    
                    # 缓存结果
                    await self._cache_feature(name, feature_value, data)
                    
                    # 更新质量评分
                    self._update_feature_quality(name, feature_value.confidence)
                    
                    return name, feature_value
                    
                except Exception as e:
                    self.logger.error(f"特征计算失败 {name}: {e}")
                    return name, None
        
        # 并行执行
        tasks = [compute_single_feature(name) for name in feature_names]
        results = await asyncio.gather(*tasks)
        
        # 整理结果
        computed_features = {}
        for name, feature_value in results:
            if feature_value is not None:
                computed_features[name] = feature_value
        
        return computed_features
    
    async def _get_cached_feature(
        self, 
        feature_name: str, 
        data: MarketData
    ) -> Optional[FeatureValue]:
        """获取缓存的特征值"""
        if not self._feature_definitions.get(feature_name):
            return None
        
        definition = self._feature_definitions[feature_name]
        cache_key = self._generate_cache_key(feature_name, data)
        
        cached_data = self._cache_manager.get(cache_key)
        if cached_data is None:
            return None
        
        # 检查缓存是否过期
        if time.time() - cached_data.timestamp > definition.cache_ttl_seconds:
            self._cache_manager.delete(cache_key)
            return None
        
        return cached_data
    
    async def _cache_feature(
        self, 
        feature_name: str, 
        feature_value: FeatureValue, 
        data: MarketData
    ) -> None:
        """缓存特征值"""
        if not self._feature_definitions.get(feature_name):
            return
        
        definition = self._feature_definitions[feature_name]
        cache_key = self._generate_cache_key(feature_name, data)
        
        self._cache_manager.set(
            cache_key, 
            feature_value, 
            ttl=definition.cache_ttl_seconds
        )
    
    def _generate_cache_key(self, feature_name: str, data: MarketData) -> str:
        """生成缓存键"""
        # 基于特征名称和数据哈希生成缓存键
        data_hash = self._hash_market_data(data)
        return f"feature_{feature_name}_{data_hash}"
    
    def _hash_market_data(self, data: MarketData) -> str:
        """生成市场数据哈希"""
        # 简化处理：基于最新价格和时间戳
        try:
            close_prices = data.get_price_series("close")
            if not close_prices:
                return "empty_data"
            
            # 使用最近几个数据点生成哈希
            recent_data = close_prices[-min(20, len(close_prices)):]
            data_str = "_".join(f"{price:.4f}" for price in recent_data)
            
            return hashlib.md5(data_str.encode()).hexdigest()[:16]
            
        except Exception as e:
            self.logger.warning(f"数据哈希计算失败: {e}")
            return f"hash_error_{int(time.time())}"
    
    def _update_computation_time(self, computation_time_ms: float) -> None:
        """更新计算时间统计"""
        if self._computation_stats["average_computation_time"] == 0:
            self._computation_stats["average_computation_time"] = computation_time_ms
        else:
            # 指数移动平均
            alpha = 0.1
            self._computation_stats["average_computation_time"] = (
                alpha * computation_time_ms + 
                (1 - alpha) * self._computation_stats["average_computation_time"]
            )
    
    def _update_feature_quality(self, feature_name: str, confidence: float) -> None:
        """更新特征质量评分"""
        self._feature_quality_scores[feature_name].append(confidence)
    
    def get_feature_quality_report(self) -> Dict[str, Dict[str, float]]:
        """获取特征质量报告"""
        report = {}
        
        for feature_name, scores in self._feature_quality_scores.items():
            if scores:
                report[feature_name] = {
                    "average_confidence": float(np.mean(scores)),
                    "min_confidence": float(np.min(scores)),
                    "max_confidence": float(np.max(scores)),
                    "std_confidence": float(np.std(scores)),
                    "sample_count": len(scores)
                }
        
        return report
    
    def get_computation_stats(self) -> Dict[str, Any]:
        """获取计算统计信息"""
        stats = self._computation_stats.copy()
        
        # 添加缓存命中率
        total_requests = stats["cache_hits"] + stats["cache_misses"]
        if total_requests > 0:
            stats["cache_hit_rate"] = stats["cache_hits"] / total_requests
        else:
            stats["cache_hit_rate"] = 0.0
        
        # 添加注册特征数量
        stats["registered_features"] = len(self._feature_definitions)
        
        return stats
    
    def list_available_features(self) -> List[Dict[str, Any]]:
        """列出可用的特征"""
        return [
            {
                "name": definition.name,
                "type": definition.feature_type.value,
                "priority": definition.priority.name,
                "description": definition.description,
                "dependencies": definition.dependencies,
                "is_streaming": definition.is_streaming,
                "cache_ttl": definition.cache_ttl_seconds
            }
            for definition in self._feature_definitions.values()
        ]


# 全局特征管道实例
_global_feature_pipeline: Optional[FeaturePipeline] = None


def get_feature_pipeline() -> FeaturePipeline:
    """获取全局特征管道实例"""
    global _global_feature_pipeline
    if _global_feature_pipeline is None:
        _global_feature_pipeline = FeaturePipeline()
    return _global_feature_pipeline


def initialize_feature_pipeline(config: FeaturePipelineConfig = None) -> FeaturePipeline:
    """初始化特征管道"""
    global _global_feature_pipeline
    _global_feature_pipeline = FeaturePipeline(config)
    return _global_feature_pipeline