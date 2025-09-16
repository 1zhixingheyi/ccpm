"""
特征工程平台 - Phase 7 AI增强交易特征处理核心

Version: v1.0 - AI增强交易实施版
Created: 2025-08-31
Purpose: 自动化特征生成、选择和优化平台

Description:
    特征工程平台，提供以下功能：
    - 自动技术指标生成
    - 基本面因子挖掘
    - 另类数据源整合
    - 特征选择和降维
    - 特征重要性分析
    - 在线特征更新

Architecture: 五层架构 - L_SERVICE/ml_strategy_service
Dependencies: 
    - sklearn (特征选择)
    - pandas/numpy (数据处理)
    - ta-lib (技术分析) 可选
    - Phase 4-5 数据服务
"""

import asyncio
import logging
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple, Union, Callable
from decimal import Decimal
from enum import Enum
from dataclasses import dataclass, field
import warnings
from concurrent.futures import ThreadPoolExecutor

# 机器学习库
from sklearn.feature_selection import (
    mutual_info_regression, mutual_info_classif,
    SelectKBest, SelectPercentile, RFE,
    SelectFromModel, VarianceThreshold
)
from sklearn.preprocessing import (
    StandardScaler, MinMaxScaler, RobustScaler,
    QuantileTransformer, PowerTransformer
)
from sklearn.decomposition import PCA, FastICA, FactorAnalysis
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.linear_model import LassoCV, RidgeCV
from sklearn.pipeline import Pipeline
import scipy.stats as stats
from scipy.signal import find_peaks

# 尝试导入talib
try:
    import talib
    TALIB_AVAILABLE = True
except ImportError:
    TALIB_AVAILABLE = False
    logging.warning("TA-Lib not available. Using custom technical indicators.")

from pydantic import BaseModel, Field

# 特征类型
class FeatureType(str, Enum):
    """特征类型"""
    PRICE_BASED = "price_based"           # 价格类特征
    VOLUME_BASED = "volume_based"         # 成交量类特征
    TECHNICAL = "technical"               # 技术指标
    FUNDAMENTAL = "fundamental"           # 基本面特征
    SENTIMENT = "sentiment"               # 情感类特征
    ALTERNATIVE = "alternative"           # 另类数据
    TIME_BASED = "time_based"            # 时间类特征
    CROSS_SECTIONAL = "cross_sectional"  # 横截面特征

class FeatureGroup(str, Enum):
    """特征组"""
    MOMENTUM = "momentum"                 # 动量类
    TREND = "trend"                      # 趋势类
    VOLATILITY = "volatility"            # 波动率类
    VOLUME_PROFILE = "volume_profile"     # 成交量分布
    SUPPORT_RESISTANCE = "support_resistance" # 支撑阻力
    PATTERN = "pattern"                  # 形态类
    FUNDAMENTAL_RATIO = "fundamental_ratio" # 财务比率
    MACRO_ECONOMIC = "macro_economic"    # 宏观经济

class SelectionMethod(str, Enum):
    """特征选择方法"""
    MUTUAL_INFO = "mutual_info"          # 互信息
    CORRELATION = "correlation"          # 相关性
    LASSO = "lasso"                     # Lasso正则化
    RANDOM_FOREST = "random_forest"      # 随机森林
    RFE = "rfe"                         # 递归特征消除
    VARIANCE = "variance"                # 方差阈值
    PCA = "pca"                         # 主成分分析

@dataclass
class FeatureConfig:
    """特征配置"""
    feature_types: List[FeatureType] = field(default_factory=list)
    lookback_periods: List[int] = field(default_factory=lambda: [5, 10, 20, 50])
    selection_method: SelectionMethod = SelectionMethod.MUTUAL_INFO
    max_features: int = 100
    selection_threshold: float = 0.01
    
    # 技术指标参数
    rsi_periods: List[int] = field(default_factory=lambda: [14, 21])
    ma_periods: List[int] = field(default_factory=lambda: [5, 10, 20, 50, 200])
    bollinger_period: int = 20
    bollinger_std: float = 2.0
    
    # 基本面特征参数
    fundamental_ratios: List[str] = field(default_factory=lambda: [
        "pe_ratio", "pb_ratio", "roe", "roa", "debt_ratio"
    ])

class FeatureMetadata(BaseModel):
    """特征元数据"""
    name: str
    feature_type: FeatureType
    feature_group: FeatureGroup
    description: str
    calculation_method: str
    importance_score: Optional[float] = None
    correlation_with_target: Optional[float] = None
    created_at: datetime = Field(default_factory=datetime.now)
    
    # 统计信息
    mean: Optional[float] = None
    std: Optional[float] = None
    min_val: Optional[float] = None
    max_val: Optional[float] = None
    null_percentage: Optional[float] = None

@dataclass
class DataResponse:
    """统一数据响应格式"""
    success: bool
    data: Any = None
    message: str = ""
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()

class FeatureEngineeringPlatform:
    """特征工程平台"""
    
    def __init__(self):
        """初始化特征工程平台"""
        self.logger = logging.getLogger(f"{__name__}.FeatureEngineeringPlatform")
        
        # 特征缓存
        self.feature_cache: Dict[str, pd.DataFrame] = {}
        self.metadata_cache: Dict[str, FeatureMetadata] = {}
        
        # 特征生成器注册
        self.feature_generators: Dict[FeatureType, Callable] = {
            FeatureType.PRICE_BASED: self._generate_price_features,
            FeatureType.VOLUME_BASED: self._generate_volume_features,
            FeatureType.TECHNICAL: self._generate_technical_features,
            FeatureType.TIME_BASED: self._generate_time_features,
        }
        
        # 线程池用于并行计算
        self.executor = ThreadPoolExecutor(max_workers=4)
        
        self.logger.info("特征工程平台初始化完成")
    
    async def initialize(self) -> DataResponse:
        """初始化特征工程平台"""
        try:
            self.logger.info("初始化特征工程平台...")
            
            # 检查依赖
            deps_status = {
                "sklearn": True,
                "scipy": True,
                "talib": TALIB_AVAILABLE
            }
            
            self.logger.info(f"依赖检查: {deps_status}")
            
            self.logger.info("特征工程平台初始化成功")
            return DataResponse(True, message="特征工程平台初始化成功")
            
        except Exception as e:
            self.logger.error(f"特征工程平台初始化失败: {e}")
            return DataResponse(False, message=f"初始化失败: {e}")
    
    async def generate_features(
        self,
        data: pd.DataFrame,
        config: FeatureConfig,
        symbol: str = "default"
    ) -> DataResponse:
        """生成特征"""
        try:
            self.logger.info(f"开始生成特征: {symbol}")
            
            if data.empty:
                return DataResponse(False, message="输入数据为空")
            
            # 并行生成不同类型的特征
            feature_tasks = []
            
            for feature_type in config.feature_types:
                if feature_type in self.feature_generators:
                    task = asyncio.create_task(
                        self._generate_feature_type(data, feature_type, config)
                    )
                    feature_tasks.append((feature_type, task))
            
            # 等待所有特征生成完成
            generated_features = {}
            feature_metadata = {}
            
            for feature_type, task in feature_tasks:
                try:
                    result = await task
                    if result.success:
                        features_df, metadata_list = result.data
                        generated_features[feature_type] = features_df
                        
                        # 存储元数据
                        for metadata in metadata_list:
                            feature_metadata[metadata.name] = metadata
                            
                except Exception as e:
                    self.logger.error(f"生成 {feature_type} 特征失败: {e}")
            
            if not generated_features:
                return DataResponse(False, message="没有成功生成任何特征")
            
            # 合并所有特征
            combined_features = await self._combine_features(generated_features)
            
            # 特征选择
            if config.selection_method and len(combined_features.columns) > config.max_features:
                selected_features = await self._select_features(
                    combined_features, 
                    config,
                    feature_metadata
                )
            else:
                selected_features = combined_features
            
            # 缓存结果
            cache_key = f"{symbol}_{datetime.now().strftime('%Y%m%d')}"
            self.feature_cache[cache_key] = selected_features
            self.metadata_cache.update(feature_metadata)
            
            self.logger.info(f"特征生成完成: {symbol} - {len(selected_features.columns)}个特征")
            
            return DataResponse(
                True,
                data={
                    "features": selected_features,
                    "metadata": feature_metadata,
                    "feature_names": list(selected_features.columns),
                    "shape": selected_features.shape
                },
                message=f"成功生成 {len(selected_features.columns)} 个特征"
            )
            
        except Exception as e:
            self.logger.error(f"生成特征失败: {e}")
            return DataResponse(False, message=f"特征生成失败: {e}")
    
    async def _generate_feature_type(
        self,
        data: pd.DataFrame,
        feature_type: FeatureType,
        config: FeatureConfig
    ) -> DataResponse:
        """生成特定类型的特征"""
        try:
            generator = self.feature_generators.get(feature_type)
            if not generator:
                return DataResponse(False, message=f"不支持的特征类型: {feature_type}")
            
            # 在线程池中执行
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                self.executor, 
                generator, 
                data, 
                config
            )
            
            return result
            
        except Exception as e:
            self.logger.error(f"生成 {feature_type} 特征失败: {e}")
            return DataResponse(False, message=f"特征生成失败: {e}")
    
    def _generate_price_features(
        self, 
        data: pd.DataFrame, 
        config: FeatureConfig
    ) -> DataResponse:
        """生成价格类特征"""
        try:
            features = pd.DataFrame(index=data.index)
            metadata_list = []
            
            # 基础价格特征
            features['price_return'] = data['close'].pct_change()
            metadata_list.append(FeatureMetadata(
                name="price_return",
                feature_type=FeatureType.PRICE_BASED,
                feature_group=FeatureGroup.MOMENTUM,
                description="价格收益率",
                calculation_method="pct_change()"
            ))
            
            features['log_return'] = np.log(data['close'] / data['close'].shift(1))
            metadata_list.append(FeatureMetadata(
                name="log_return",
                feature_type=FeatureType.PRICE_BASED,
                feature_group=FeatureGroup.MOMENTUM,
                description="对数收益率",
                calculation_method="log(close_t / close_{t-1})"
            ))
            
            # 价格位置特征
            for period in config.lookback_periods:
                # 价格在N期内的相对位置
                price_min = data['low'].rolling(period).min()
                price_max = data['high'].rolling(period).max()
                features[f'price_position_{period}'] = (data['close'] - price_min) / (price_max - price_min)
                
                metadata_list.append(FeatureMetadata(
                    name=f"price_position_{period}",
                    feature_type=FeatureType.PRICE_BASED,
                    feature_group=FeatureGroup.SUPPORT_RESISTANCE,
                    description=f"{period}期价格相对位置",
                    calculation_method=f"(close - min_{period}) / (max_{period} - min_{period})"
                ))
                
                # 价格距离移动平均线
                ma = data['close'].rolling(period).mean()
                features[f'price_ma_ratio_{period}'] = data['close'] / ma
                features[f'price_ma_diff_{period}'] = (data['close'] - ma) / ma
                
                metadata_list.append(FeatureMetadata(
                    name=f"price_ma_ratio_{period}",
                    feature_type=FeatureType.PRICE_BASED,
                    feature_group=FeatureGroup.TREND,
                    description=f"价格相对{period}期移动平均比率",
                    calculation_method=f"close / ma_{period}"
                ))
            
            # 价格动量特征
            for period in [1, 2, 3, 5, 10, 20]:
                features[f'price_momentum_{period}'] = (
                    data['close'] / data['close'].shift(period) - 1
                )
                
                metadata_list.append(FeatureMetadata(
                    name=f"price_momentum_{period}",
                    feature_type=FeatureType.PRICE_BASED,
                    feature_group=FeatureGroup.MOMENTUM,
                    description=f"{period}期价格动量",
                    calculation_method=f"(close_t / close_{t-period}) - 1"
                ))
            
            # 价格加速度特征
            for period in [5, 10, 20]:
                momentum = data['close'] / data['close'].shift(period) - 1
                features[f'price_acceleration_{period}'] = momentum - momentum.shift(period)
                
                metadata_list.append(FeatureMetadata(
                    name=f"price_acceleration_{period}",
                    feature_type=FeatureType.PRICE_BASED,
                    feature_group=FeatureGroup.MOMENTUM,
                    description=f"{period}期价格加速度",
                    calculation_method=f"momentum_t - momentum_{t-period}"
                ))
            
            # 高低价比率
            features['hl_ratio'] = data['high'] / data['low']
            features['oc_ratio'] = data['open'] / data['close']
            features['range_ratio'] = (data['high'] - data['low']) / data['close']
            
            for name, desc in [
                ('hl_ratio', '最高最低价比率'),
                ('oc_ratio', '开收盘价比率'),
                ('range_ratio', '价格区间比率')
            ]:
                metadata_list.append(FeatureMetadata(
                    name=name,
                    feature_type=FeatureType.PRICE_BASED,
                    feature_group=FeatureGroup.VOLATILITY,
                    description=desc,
                    calculation_method=name
                ))
            
            return DataResponse(True, data=(features, metadata_list))
            
        except Exception as e:
            self.logger.error(f"生成价格特征失败: {e}")
            return DataResponse(False, message=f"价格特征生成失败: {e}")
    
    def _generate_volume_features(
        self, 
        data: pd.DataFrame, 
        config: FeatureConfig
    ) -> DataResponse:
        """生成成交量类特征"""
        try:
            features = pd.DataFrame(index=data.index)
            metadata_list = []
            
            # 基础成交量特征
            features['volume_change'] = data['volume'].pct_change()
            features['volume_ma_ratio'] = data['volume'] / data['volume'].rolling(20).mean()
            
            metadata_list.extend([
                FeatureMetadata(
                    name="volume_change",
                    feature_type=FeatureType.VOLUME_BASED,
                    feature_group=FeatureGroup.VOLUME_PROFILE,
                    description="成交量变化率",
                    calculation_method="volume.pct_change()"
                ),
                FeatureMetadata(
                    name="volume_ma_ratio",
                    feature_type=FeatureType.VOLUME_BASED,
                    feature_group=FeatureGroup.VOLUME_PROFILE,
                    description="成交量相对均值比率",
                    calculation_method="volume / ma_20(volume)"
                )
            ])
            
            # 价量关系
            features['price_volume_trend'] = (
                (data['close'] - data['close'].shift(1)) * data['volume']
            ).rolling(10).sum()
            
            features['volume_price_ratio'] = data['volume'] / data['close']
            
            # 成交量分布特征
            for period in config.lookback_periods:
                vol_mean = data['volume'].rolling(period).mean()
                vol_std = data['volume'].rolling(period).std()
                
                features[f'volume_zscore_{period}'] = (data['volume'] - vol_mean) / vol_std
                features[f'volume_percentile_{period}'] = (
                    data['volume'].rolling(period).rank() / period
                )
                
                metadata_list.extend([
                    FeatureMetadata(
                        name=f"volume_zscore_{period}",
                        feature_type=FeatureType.VOLUME_BASED,
                        feature_group=FeatureGroup.VOLUME_PROFILE,
                        description=f"{period}期成交量Z分数",
                        calculation_method=f"(volume - mean_{period}) / std_{period}"
                    ),
                    FeatureMetadata(
                        name=f"volume_percentile_{period}",
                        feature_type=FeatureType.VOLUME_BASED,
                        feature_group=FeatureGroup.VOLUME_PROFILE,
                        description=f"{period}期成交量百分位",
                        calculation_method=f"rank_{period}(volume) / {period}"
                    )
                ])
            
            # 量价确认信号
            price_up = data['close'] > data['close'].shift(1)
            volume_up = data['volume'] > data['volume'].shift(1)
            
            features['volume_price_confirm'] = (
                (price_up & volume_up) | (~price_up & ~volume_up)
            ).astype(int)
            
            metadata_list.append(FeatureMetadata(
                name="volume_price_confirm",
                feature_type=FeatureType.VOLUME_BASED,
                feature_group=FeatureGroup.VOLUME_PROFILE,
                description="量价确认信号",
                calculation_method="price_direction == volume_direction"
            ))
            
            return DataResponse(True, data=(features, metadata_list))
            
        except Exception as e:
            self.logger.error(f"生成成交量特征失败: {e}")
            return DataResponse(False, message=f"成交量特征生成失败: {e}")
    
    def _generate_technical_features(
        self, 
        data: pd.DataFrame, 
        config: FeatureConfig
    ) -> DataResponse:
        """生成技术指标特征"""
        try:
            features = pd.DataFrame(index=data.index)
            metadata_list = []
            
            # RSI指标
            for period in config.rsi_periods:
                if TALIB_AVAILABLE:
                    rsi = talib.RSI(data['close'].values, timeperiod=period)
                    features[f'rsi_{period}'] = rsi
                else:
                    rsi = self._calculate_rsi(data['close'], period)
                    features[f'rsi_{period}'] = rsi
                
                metadata_list.append(FeatureMetadata(
                    name=f"rsi_{period}",
                    feature_type=FeatureType.TECHNICAL,
                    feature_group=FeatureGroup.MOMENTUM,
                    description=f"{period}期RSI指标",
                    calculation_method=f"RSI({period})"
                ))
            
            # MACD指标
            if TALIB_AVAILABLE:
                macd, signal, histogram = talib.MACD(data['close'].values)
                features['macd'] = macd
                features['macd_signal'] = signal
                features['macd_histogram'] = histogram
            else:
                macd, signal, histogram = self._calculate_macd(data['close'])
                features['macd'] = macd
                features['macd_signal'] = signal
                features['macd_histogram'] = histogram
            
            for name, desc in [
                ('macd', 'MACD主线'),
                ('macd_signal', 'MACD信号线'),
                ('macd_histogram', 'MACD柱状图')
            ]:
                metadata_list.append(FeatureMetadata(
                    name=name,
                    feature_type=FeatureType.TECHNICAL,
                    feature_group=FeatureGroup.TREND,
                    description=desc,
                    calculation_method="MACD(12,26,9)"
                ))
            
            # 布林带
            bb_period = config.bollinger_period
            bb_std = config.bollinger_std
            
            if TALIB_AVAILABLE:
                bb_upper, bb_middle, bb_lower = talib.BBANDS(
                    data['close'].values, 
                    timeperiod=bb_period,
                    nbdevup=bb_std,
                    nbdevdn=bb_std
                )
            else:
                bb_upper, bb_middle, bb_lower = self._calculate_bollinger_bands(
                    data['close'], bb_period, bb_std
                )
            
            features['bb_upper'] = bb_upper
            features['bb_middle'] = bb_middle
            features['bb_lower'] = bb_lower
            features['bb_width'] = (bb_upper - bb_lower) / bb_middle
            features['bb_position'] = (data['close'] - bb_lower) / (bb_upper - bb_lower)
            
            # KDJ指标
            if TALIB_AVAILABLE:
                k_percent, d_percent = talib.STOCH(
                    data['high'].values,
                    data['low'].values,
                    data['close'].values
                )
                features['kdj_k'] = k_percent
                features['kdj_d'] = d_percent
                features['kdj_j'] = 3 * k_percent - 2 * d_percent
            else:
                k, d, j = self._calculate_kdj(data)
                features['kdj_k'] = k
                features['kdj_d'] = d
                features['kdj_j'] = j
            
            # 移动平均线系统
            ma_features = self._generate_ma_system(data['close'], config.ma_periods)
            for name, values in ma_features.items():
                features[name] = values
                metadata_list.append(FeatureMetadata(
                    name=name,
                    feature_type=FeatureType.TECHNICAL,
                    feature_group=FeatureGroup.TREND,
                    description=f"移动平均线特征: {name}",
                    calculation_method=name
                ))
            
            # 波动率指标
            atr = self._calculate_atr(data)
            features['atr'] = atr
            features['atr_ratio'] = atr / data['close']
            
            # 价格通道
            for period in [10, 20]:
                channel_high = data['high'].rolling(period).max()
                channel_low = data['low'].rolling(period).min()
                
                features[f'channel_position_{period}'] = (
                    (data['close'] - channel_low) / (channel_high - channel_low)
                )
                
                features[f'channel_width_{period}'] = (
                    (channel_high - channel_low) / data['close']
                )
            
            return DataResponse(True, data=(features, metadata_list))
            
        except Exception as e:
            self.logger.error(f"生成技术指标失败: {e}")
            return DataResponse(False, message=f"技术指标生成失败: {e}")
    
    def _generate_time_features(
        self, 
        data: pd.DataFrame, 
        config: FeatureConfig
    ) -> DataResponse:
        """生成时间类特征"""
        try:
            features = pd.DataFrame(index=data.index)
            metadata_list = []
            
            # 基础时间特征
            if hasattr(data.index, 'hour'):
                features['hour'] = data.index.hour
                features['hour_sin'] = np.sin(2 * np.pi * data.index.hour / 24)
                features['hour_cos'] = np.cos(2 * np.pi * data.index.hour / 24)
            
            if hasattr(data.index, 'dayofweek'):
                features['day_of_week'] = data.index.dayofweek
                features['is_monday'] = (data.index.dayofweek == 0).astype(int)
                features['is_friday'] = (data.index.dayofweek == 4).astype(int)
            
            if hasattr(data.index, 'month'):
                features['month'] = data.index.month
                features['month_sin'] = np.sin(2 * np.pi * data.index.month / 12)
                features['month_cos'] = np.cos(2 * np.pi * data.index.month / 12)
            
            if hasattr(data.index, 'quarter'):
                features['quarter'] = data.index.quarter
            
            # 节假日特征（简化版）
            if hasattr(data.index, 'month') and hasattr(data.index, 'day'):
                # 春节前后效应（简化）
                features['near_spring_festival'] = (
                    ((data.index.month == 1) & (data.index.day <= 31)) |
                    ((data.index.month == 2) & (data.index.day <= 15))
                ).astype(int)
                
                # 年末效应
                features['year_end'] = (
                    (data.index.month == 12) & (data.index.day >= 20)
                ).astype(int)
            
            # 添加元数据
            for col in features.columns:
                metadata_list.append(FeatureMetadata(
                    name=col,
                    feature_type=FeatureType.TIME_BASED,
                    feature_group=FeatureGroup.PATTERN,
                    description=f"时间特征: {col}",
                    calculation_method=f"datetime.{col}"
                ))
            
            return DataResponse(True, data=(features, metadata_list))
            
        except Exception as e:
            self.logger.error(f"生成时间特征失败: {e}")
            return DataResponse(False, message=f"时间特征生成失败: {e}")
    
    # 辅助计算方法
    def _calculate_rsi(self, prices: pd.Series, window: int = 14) -> pd.Series:
        """计算RSI"""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=window).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=window).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def _calculate_macd(
        self, 
        prices: pd.Series, 
        fast: int = 12, 
        slow: int = 26, 
        signal_period: int = 9
    ) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """计算MACD"""
        ema_fast = prices.ewm(span=fast).mean()
        ema_slow = prices.ewm(span=slow).mean()
        macd = ema_fast - ema_slow
        signal = macd.ewm(span=signal_period).mean()
        histogram = macd - signal
        return macd, signal, histogram
    
    def _calculate_bollinger_bands(
        self, 
        prices: pd.Series, 
        window: int = 20, 
        num_std: float = 2.0
    ) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """计算布林带"""
        middle = prices.rolling(window=window).mean()
        std = prices.rolling(window=window).std()
        upper = middle + (std * num_std)
        lower = middle - (std * num_std)
        return upper, middle, lower
    
    def _calculate_kdj(self, data: pd.DataFrame, period: int = 9) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """计算KDJ指标"""
        low_min = data['low'].rolling(window=period).min()
        high_max = data['high'].rolling(window=period).max()
        
        rsv = (data['close'] - low_min) / (high_max - low_min) * 100
        k = rsv.ewm(com=2).mean()
        d = k.ewm(com=2).mean()
        j = 3 * k - 2 * d
        
        return k, d, j
    
    def _calculate_atr(self, data: pd.DataFrame, period: int = 14) -> pd.Series:
        """计算平均真实范围ATR"""
        high_low = data['high'] - data['low']
        high_close = (data['high'] - data['close'].shift(1)).abs()
        low_close = (data['low'] - data['close'].shift(1)).abs()
        
        tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        atr = tr.rolling(window=period).mean()
        return atr
    
    def _generate_ma_system(self, prices: pd.Series, periods: List[int]) -> Dict[str, pd.Series]:
        """生成移动平均线系统特征"""
        features = {}
        
        # 计算各期移动平均线
        mas = {}
        for period in periods:
            ma = prices.rolling(period).mean()
            mas[period] = ma
            features[f'ma_{period}'] = ma
            features[f'price_ma_ratio_{period}'] = prices / ma
        
        # 移动平均线之间的关系
        sorted_periods = sorted(periods)
        for i in range(len(sorted_periods) - 1):
            short_period = sorted_periods[i]
            long_period = sorted_periods[i + 1]
            
            if short_period in mas and long_period in mas:
                features[f'ma_ratio_{short_period}_{long_period}'] = (
                    mas[short_period] / mas[long_period]
                )
                
                # 金叉死叉信号
                cross_signal = (mas[short_period] > mas[long_period]).astype(int)
                features[f'ma_cross_{short_period}_{long_period}'] = cross_signal.diff()
        
        return features
    
    async def _combine_features(self, feature_dict: Dict[FeatureType, pd.DataFrame]) -> pd.DataFrame:
        """合并不同类型的特征"""
        try:
            combined_df = pd.DataFrame()
            
            for feature_type, features_df in feature_dict.items():
                if not features_df.empty:
                    # 添加特征类型前缀避免重名
                    prefix = feature_type.value[:3] + "_"
                    features_df = features_df.add_prefix(prefix)
                    
                    if combined_df.empty:
                        combined_df = features_df.copy()
                    else:
                        combined_df = combined_df.join(features_df, how='outer')
            
            # 删除全为NaN的列
            combined_df = combined_df.dropna(axis=1, how='all')
            
            # 前向填充NaN值
            combined_df = combined_df.fillna(method='ffill')
            
            # 删除仍有NaN的行
            combined_df = combined_df.dropna()
            
            return combined_df
            
        except Exception as e:
            self.logger.error(f"合并特征失败: {e}")
            return pd.DataFrame()
    
    async def _select_features(
        self,
        features: pd.DataFrame,
        config: FeatureConfig,
        metadata: Dict[str, FeatureMetadata],
        target: Optional[pd.Series] = None
    ) -> pd.DataFrame:
        """特征选择"""
        try:
            if features.empty:
                return features
            
            selected_features = features.copy()
            
            # 1. 方差阈值过滤
            variance_threshold = VarianceThreshold(threshold=0.01)
            try:
                selected_mask = variance_threshold.fit_transform(selected_features.fillna(0))
                selected_columns = features.columns[variance_threshold.get_support()]
                selected_features = selected_features[selected_columns]
                self.logger.info(f"方差过滤后特征数: {len(selected_columns)}")
            except Exception as e:
                self.logger.warning(f"方差过滤失败: {e}")
            
            # 2. 相关性过滤
            try:
                corr_matrix = selected_features.corr().abs()
                upper_triangle = corr_matrix.where(
                    np.triu(np.ones(corr_matrix.shape), k=1).astype(bool)
                )
                
                # 找出高度相关的特征对
                high_corr_pairs = [
                    column for column in upper_triangle.columns 
                    if any(upper_triangle[column] > 0.95)
                ]
                
                # 删除高度相关的特征
                selected_features = selected_features.drop(columns=high_corr_pairs)
                self.logger.info(f"相关性过滤后特征数: {len(selected_features.columns)}")
            except Exception as e:
                self.logger.warning(f"相关性过滤失败: {e}")
            
            # 3. 基于重要性的特征选择
            if target is not None and len(selected_features.columns) > config.max_features:
                try:
                    if config.selection_method == SelectionMethod.MUTUAL_INFO:
                        # 互信息特征选择
                        selector = SelectKBest(
                            mutual_info_regression, 
                            k=config.max_features
                        )
                        
                        X_selected = selector.fit_transform(
                            selected_features.fillna(0), 
                            target.fillna(target.mean())
                        )
                        selected_columns = selected_features.columns[selector.get_support()]
                        selected_features = selected_features[selected_columns]
                        
                        # 更新特征重要性
                        feature_scores = selector.scores_
                        for i, col in enumerate(selected_columns):
                            if col in metadata:
                                metadata[col].importance_score = feature_scores[i]
                    
                    elif config.selection_method == SelectionMethod.RANDOM_FOREST:
                        # 随机森林特征重要性
                        rf = RandomForestRegressor(n_estimators=50, random_state=42)
                        rf.fit(selected_features.fillna(0), target.fillna(target.mean()))
                        
                        # 获取特征重要性
                        importances = rf.feature_importances_
                        indices = np.argsort(importances)[::-1][:config.max_features]
                        
                        selected_columns = selected_features.columns[indices]
                        selected_features = selected_features[selected_columns]
                        
                        # 更新重要性分数
                        for i, col in enumerate(selected_columns):
                            if col in metadata:
                                metadata[col].importance_score = importances[indices[i]]
                    
                    self.logger.info(f"重要性过滤后特征数: {len(selected_features.columns)}")
                    
                except Exception as e:
                    self.logger.warning(f"重要性特征选择失败: {e}")
            
            return selected_features
            
        except Exception as e:
            self.logger.error(f"特征选择失败: {e}")
            return features
    
    async def analyze_feature_importance(
        self,
        features: pd.DataFrame,
        target: pd.Series,
        method: str = "random_forest"
    ) -> DataResponse:
        """分析特征重要性"""
        try:
            if features.empty or target.empty:
                return DataResponse(False, message="输入数据为空")
            
            # 对齐数据
            common_index = features.index.intersection(target.index)
            features_aligned = features.loc[common_index].fillna(0)
            target_aligned = target.loc[common_index].fillna(target.mean())
            
            importance_results = {}
            
            if method == "random_forest":
                # 随机森林重要性
                rf = RandomForestRegressor(n_estimators=100, random_state=42)
                rf.fit(features_aligned, target_aligned)
                
                importances = rf.feature_importances_
                feature_names = features_aligned.columns
                
                importance_results["random_forest"] = dict(zip(feature_names, importances))
            
            elif method == "mutual_info":
                # 互信息重要性
                mi_scores = mutual_info_regression(features_aligned, target_aligned)
                feature_names = features_aligned.columns
                
                importance_results["mutual_info"] = dict(zip(feature_names, mi_scores))
            
            elif method == "correlation":
                # 相关系数重要性
                correlations = features_aligned.corrwith(target_aligned).abs()
                importance_results["correlation"] = correlations.to_dict()
            
            # 排序结果
            for method_name, scores in importance_results.items():
                sorted_scores = sorted(scores.items(), key=lambda x: x[1], reverse=True)
                importance_results[method_name] = dict(sorted_scores)
            
            return DataResponse(
                True,
                data=importance_results,
                message=f"特征重要性分析完成 - {method} 方法"
            )
            
        except Exception as e:
            self.logger.error(f"特征重要性分析失败: {e}")
            return DataResponse(False, message=f"分析失败: {e}")
    
    async def get_feature_statistics(self, features: pd.DataFrame) -> DataResponse:
        """获取特征统计信息"""
        try:
            if features.empty:
                return DataResponse(False, message="特征数据为空")
            
            stats_dict = {}
            
            for col in features.columns:
                series = features[col]
                
                stats_dict[col] = {
                    "count": series.count(),
                    "mean": series.mean(),
                    "std": series.std(),
                    "min": series.min(),
                    "25%": series.quantile(0.25),
                    "50%": series.quantile(0.50),
                    "75%": series.quantile(0.75),
                    "max": series.max(),
                    "null_count": series.isna().sum(),
                    "null_percentage": series.isna().sum() / len(series) * 100,
                    "unique_values": series.nunique(),
                    "skewness": series.skew(),
                    "kurtosis": series.kurtosis()
                }
            
            return DataResponse(
                True,
                data=stats_dict,
                message=f"获取 {len(features.columns)} 个特征的统计信息"
            )
            
        except Exception as e:
            self.logger.error(f"获取特征统计失败: {e}")
            return DataResponse(False, message=f"统计分析失败: {e}")
    
    async def health_check(self) -> DataResponse:
        """健康检查"""
        try:
            health_status = {
                "platform_status": "healthy",
                "talib_available": TALIB_AVAILABLE,
                "cached_features": len(self.feature_cache),
                "cached_metadata": len(self.metadata_cache),
                "supported_feature_types": [ft.value for ft in FeatureType],
                "thread_pool_workers": self.executor._max_workers
            }
            
            return DataResponse(True, data=health_status, message="特征工程平台运行正常")
            
        except Exception as e:
            return DataResponse(False, message=f"健康检查失败: {e}")
    
    def __del__(self):
        """清理资源"""
        if hasattr(self, 'executor'):
            self.executor.shutdown(wait=True)