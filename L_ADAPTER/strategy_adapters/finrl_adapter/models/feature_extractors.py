"""
File Version: v1.0
Created Date: 2025-08-29
Last Modified: 2025-08-29
Author: Claude-05 (Adapter Layer专用开发者)  
Purpose: FinRL特征提取器实现
Dependencies: torch, numpy, pandas, ta
Status: Production Ready

Description:
    专用于量化交易的特征提取器集合，支持技术指标计算、价格模式识别、
    时间序列特征提取和多维度特征融合，为强化学习提供高质量的输入特征。

Change History:
- v1.0 (2025-08-29): 初始版本，实现完整特征提取器系统
"""

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from typing import Dict, List, Tuple, Optional, Any, Union
import logging
from datetime import datetime, timedelta
from dataclasses import dataclass
import warnings
warnings.filterwarnings("ignore")

# 技术指标库
try:
    import talib
    TALIB_AVAILABLE = True
except ImportError:
    TALIB_AVAILABLE = False
    logging.warning("TA-Lib not available, using simplified indicators")

logger = logging.getLogger(__name__)


@dataclass
class FeatureConfig:
    """特征提取配置"""
    # 时间窗口设置
    lookback_window: int = 30
    prediction_window: int = 1
    
    # 技术指标配置
    enable_trend_indicators: bool = True
    enable_momentum_indicators: bool = True
    enable_volatility_indicators: bool = True
    enable_volume_indicators: bool = True
    
    # 价格模式识别
    enable_candlestick_patterns: bool = True
    enable_chart_patterns: bool = True
    
    # 高级特征
    enable_fractal_features: bool = False
    enable_wavelet_features: bool = False
    enable_fourier_features: bool = False
    
    # 归一化设置
    normalize_features: bool = True
    scaling_method: str = "robust"  # "standard", "minmax", "robust"


class TechnicalIndicators:
    """技术指标计算器"""
    
    @staticmethod
    def calculate_trend_indicators(data: pd.DataFrame, config: FeatureConfig) -> pd.DataFrame:
        """计算趋势指标"""
        df = data.copy()
        
        # 移动平均线
        df['sma_5'] = df['close'].rolling(window=5).mean()
        df['sma_10'] = df['close'].rolling(window=10).mean()
        df['sma_20'] = df['close'].rolling(window=20).mean()
        df['sma_50'] = df['close'].rolling(window=50).mean()
        
        # 指数移动平均
        df['ema_5'] = df['close'].ewm(span=5).mean()
        df['ema_10'] = df['close'].ewm(span=10).mean()
        df['ema_20'] = df['close'].ewm(span=20).mean()
        
        # MACD
        ema12 = df['close'].ewm(span=12).mean()
        ema26 = df['close'].ewm(span=26).mean()
        df['macd'] = ema12 - ema26
        df['macd_signal'] = df['macd'].ewm(span=9).mean()
        df['macd_histogram'] = df['macd'] - df['macd_signal']
        
        # ADX (趋势强度)
        if TALIB_AVAILABLE:
            df['adx'] = talib.ADX(df['high'], df['low'], df['close'], timeperiod=14)
            df['plus_di'] = talib.PLUS_DI(df['high'], df['low'], df['close'], timeperiod=14)
            df['minus_di'] = talib.MINUS_DI(df['high'], df['low'], df['close'], timeperiod=14)
        else:
            # 简化版ADX计算
            df['adx'] = df['close'].rolling(14).std() / df['close'].rolling(14).mean() * 100
            df['plus_di'] = np.where(df['close'] > df['close'].shift(1), 
                                   (df['close'] - df['close'].shift(1)) / df['close'].shift(1) * 100, 0)
            df['minus_di'] = np.where(df['close'] < df['close'].shift(1), 
                                    (df['close'].shift(1) - df['close']) / df['close'].shift(1) * 100, 0)
        
        # Parabolic SAR
        if TALIB_AVAILABLE:
            df['sar'] = talib.SAR(df['high'], df['low'], acceleration=0.02, maximum=0.2)
        
        return df
    
    @staticmethod
    def calculate_momentum_indicators(data: pd.DataFrame, config: FeatureConfig) -> pd.DataFrame:
        """计算动量指标"""
        df = data.copy()
        
        # RSI
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['rsi'] = 100 - (100 / (1 + rs))
        
        # 快速RSI
        gain_fast = (delta.where(delta > 0, 0)).rolling(window=7).mean()
        loss_fast = (-delta.where(delta < 0, 0)).rolling(window=7).mean()
        rs_fast = gain_fast / loss_fast
        df['rsi_fast'] = 100 - (100 / (1 + rs_fast))
        
        # 随机指标 KD
        low_14 = df['low'].rolling(window=14).min()
        high_14 = df['high'].rolling(window=14).max()
        df['k_percent'] = 100 * (df['close'] - low_14) / (high_14 - low_14)
        df['d_percent'] = df['k_percent'].rolling(window=3).mean()
        
        # Williams %R
        df['williams_r'] = -100 * (high_14 - df['close']) / (high_14 - low_14)
        
        # CCI (商品通道指标)
        typical_price = (df['high'] + df['low'] + df['close']) / 3
        sma_tp = typical_price.rolling(window=20).mean()
        mad = typical_price.rolling(window=20).apply(lambda x: np.mean(np.abs(x - x.mean())))
        df['cci'] = (typical_price - sma_tp) / (0.015 * mad)
        
        # ROC (变动率指标)
        df['roc'] = ((df['close'] - df['close'].shift(12)) / df['close'].shift(12)) * 100
        
        # MFI (资金流量指标)
        typical_price = (df['high'] + df['low'] + df['close']) / 3
        money_flow = typical_price * df['volume']
        positive_flow = money_flow.where(typical_price > typical_price.shift(1), 0).rolling(14).sum()
        negative_flow = money_flow.where(typical_price < typical_price.shift(1), 0).rolling(14).sum()
        df['mfi'] = 100 - (100 / (1 + positive_flow / negative_flow))
        
        return df
    
    @staticmethod
    def calculate_volatility_indicators(data: pd.DataFrame, config: FeatureConfig) -> pd.DataFrame:
        """计算波动率指标"""
        df = data.copy()
        
        # 布林带
        df['bb_middle'] = df['close'].rolling(window=20).mean()
        bb_std = df['close'].rolling(window=20).std()
        df['bb_upper'] = df['bb_middle'] + (bb_std * 2)
        df['bb_lower'] = df['bb_middle'] - (bb_std * 2)
        df['bb_width'] = (df['bb_upper'] - df['bb_lower']) / df['bb_middle']
        df['bb_percent'] = (df['close'] - df['bb_lower']) / (df['bb_upper'] - df['bb_lower'])
        
        # ATR (真实波幅)
        high_low = df['high'] - df['low']
        high_close = np.abs(df['high'] - df['close'].shift())
        low_close = np.abs(df['low'] - df['close'].shift())
        ranges = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        df['atr'] = ranges.rolling(window=14).mean()
        
        # 价格波动率
        df['volatility'] = df['close'].rolling(window=20).std() / df['close'].rolling(window=20).mean()
        
        # 历史波动率 (年化)
        returns = df['close'].pct_change()
        df['hist_volatility'] = returns.rolling(window=30).std() * np.sqrt(252) * 100
        
        # Keltner通道
        keltner_middle = df['close'].ewm(span=20).mean()
        df['keltner_upper'] = keltner_middle + (2 * df['atr'])
        df['keltner_lower'] = keltner_middle - (2 * df['atr'])
        
        return df
    
    @staticmethod
    def calculate_volume_indicators(data: pd.DataFrame, config: FeatureConfig) -> pd.DataFrame:
        """计算成交量指标"""
        df = data.copy()
        
        # 成交量移动平均
        df['volume_sma'] = df['volume'].rolling(window=20).mean()
        df['volume_ratio'] = df['volume'] / df['volume_sma']
        
        # OBV (能量潮)
        df['obv'] = (df['volume'] * np.sign(df['close'].diff())).cumsum()
        df['obv_sma'] = df['obv'].rolling(window=20).mean()
        
        # AD Line (聚散线)
        clv = ((df['close'] - df['low']) - (df['high'] - df['close'])) / (df['high'] - df['low'])
        clv = clv.fillna(0)
        df['ad_line'] = (clv * df['volume']).cumsum()
        
        # VWAP (成交量加权平均价)
        df['vwap'] = (df['close'] * df['volume']).rolling(window=20).sum() / df['volume'].rolling(window=20).sum()
        
        # 价格-成交量趋势
        df['pvt'] = ((df['close'] - df['close'].shift(1)) / df['close'].shift(1) * df['volume']).cumsum()
        
        # 成交量震荡器
        volume_short = df['volume'].rolling(window=5).mean()
        volume_long = df['volume'].rolling(window=20).mean()
        df['volume_oscillator'] = ((volume_short - volume_long) / volume_long) * 100
        
        return df


class PatternRecognition:
    """价格模式识别器"""
    
    @staticmethod
    def detect_candlestick_patterns(data: pd.DataFrame) -> pd.DataFrame:
        """检测K线形态"""
        df = data.copy()
        
        # 基础K线形态
        body = abs(df['close'] - df['open'])
        upper_shadow = df['high'] - np.maximum(df['open'], df['close'])
        lower_shadow = np.minimum(df['open'], df['close']) - df['low']
        
        # 十字星
        df['doji'] = (body / (df['high'] - df['low']) < 0.1).astype(int)
        
        # 锤头线
        df['hammer'] = ((lower_shadow > body * 2) & (upper_shadow < body * 0.1)).astype(int)
        
        # 上吊线
        df['hanging_man'] = ((lower_shadow > body * 2) & (upper_shadow < body * 0.1) & 
                           (df['close'] < df['open'])).astype(int)
        
        # 流星线
        df['shooting_star'] = ((upper_shadow > body * 2) & (lower_shadow < body * 0.1)).astype(int)
        
        # 吞没形态
        df['bullish_engulfing'] = ((df['close'] > df['open']) & 
                                 (df['close'].shift(1) < df['open'].shift(1)) &
                                 (df['close'] > df['open'].shift(1)) &
                                 (df['open'] < df['close'].shift(1))).astype(int)
        
        df['bearish_engulfing'] = ((df['close'] < df['open']) & 
                                 (df['close'].shift(1) > df['open'].shift(1)) &
                                 (df['close'] < df['open'].shift(1)) &
                                 (df['open'] > df['close'].shift(1))).astype(int)
        
        if TALIB_AVAILABLE:
            # 使用TA-Lib的更多K线形态
            df['morning_star'] = talib.CDLMORNINGSTAR(df['open'], df['high'], df['low'], df['close'])
            df['evening_star'] = talib.CDLEVENINGSTAR(df['open'], df['high'], df['low'], df['close'])
            df['three_white_soldiers'] = talib.CDL3WHITESOLDIERS(df['open'], df['high'], df['low'], df['close'])
            df['three_black_crows'] = talib.CDL3BLACKCROWS(df['open'], df['high'], df['low'], df['close'])
        
        return df
    
    @staticmethod
    def detect_chart_patterns(data: pd.DataFrame, window: int = 20) -> pd.DataFrame:
        """检测图表形态"""
        df = data.copy()
        
        # 支撑阻力位
        df['resistance'] = df['high'].rolling(window=window, center=True).max()
        df['support'] = df['low'].rolling(window=window, center=True).min()
        
        # 趋势线
        def calculate_trend_strength(prices, window):
            trends = []
            for i in range(len(prices)):
                if i < window:
                    trends.append(0)
                else:
                    y = prices[i-window:i].values
                    x = np.arange(len(y))
                    slope = np.polyfit(x, y, 1)[0]
                    trends.append(slope)
            return pd.Series(trends, index=prices.index)
        
        df['trend_strength'] = calculate_trend_strength(df['close'], window)
        
        # 突破信号
        df['breakout_up'] = ((df['close'] > df['resistance'].shift(1)) & 
                           (df['close'].shift(1) <= df['resistance'].shift(1))).astype(int)
        
        df['breakout_down'] = ((df['close'] < df['support'].shift(1)) & 
                             (df['close'].shift(1) >= df['support'].shift(1))).astype(int)
        
        # 缺口检测
        df['gap_up'] = (df['low'] > df['high'].shift(1)).astype(int)
        df['gap_down'] = (df['high'] < df['low'].shift(1)).astype(int)
        
        return df


class AdvancedFeatures:
    """高级特征提取器"""
    
    @staticmethod
    def calculate_fractal_features(data: pd.DataFrame) -> pd.DataFrame:
        """计算分形特征"""
        df = data.copy()
        
        # Hurst指数估计
        def hurst_exponent(ts, max_lag=20):
            lags = range(2, max_lag + 1)
            tau = [np.std(np.subtract(ts[lag:], ts[:-lag])) for lag in lags]
            poly = np.polyfit(np.log(lags), np.log(tau), 1)
            return poly[0] * 2.0
        
        df['hurst'] = df['close'].rolling(window=50).apply(
            lambda x: hurst_exponent(x) if len(x) == 50 else np.nan
        )
        
        # 分形维数
        def fractal_dimension(ts, max_scale=20):
            scales = range(1, max_scale + 1)
            fluctuations = []
            for scale in scales:
                scaled_ts = [np.mean(ts[i:i+scale]) for i in range(0, len(ts), scale)]
                if len(scaled_ts) > 1:
                    fluctuations.append(np.std(scaled_ts))
                else:
                    fluctuations.append(np.nan)
            
            valid_data = [(np.log(s), np.log(f)) for s, f in zip(scales, fluctuations) 
                         if not np.isnan(f) and f > 0]
            if len(valid_data) > 2:
                slope = np.polyfit([x[0] for x in valid_data], [x[1] for x in valid_data], 1)[0]
                return 2 - slope
            return np.nan
        
        df['fractal_dim'] = df['close'].rolling(window=30).apply(
            lambda x: fractal_dimension(x) if len(x) == 30 else np.nan
        )
        
        return df
    
    @staticmethod
    def calculate_fourier_features(data: pd.DataFrame, n_components: int = 5) -> pd.DataFrame:
        """计算傅里叶变换特征"""
        df = data.copy()
        
        # 短时傅里叶变换
        def extract_fft_features(ts, n_components):
            if len(ts) < n_components * 2:
                return [np.nan] * (n_components * 2)
            
            fft = np.fft.fft(ts)
            freqs = np.fft.fftfreq(len(ts))
            
            # 提取主要频率分量
            amplitudes = np.abs(fft[:n_components])
            phases = np.angle(fft[:n_components])
            
            return list(amplitudes) + list(phases)
        
        # 应用FFT特征提取
        fft_features = df['close'].rolling(window=50).apply(
            lambda x: extract_fft_features(x, n_components), raw=False, result_type='expand'
        )
        
        # 添加FFT特征到DataFrame
        for i in range(n_components):
            df[f'fft_amplitude_{i}'] = fft_features.iloc[:, i] if fft_features.shape[1] > i else np.nan
            df[f'fft_phase_{i}'] = fft_features.iloc[:, i + n_components] if fft_features.shape[1] > i + n_components else np.nan
        
        return df


class FeatureExtractor:
    """主特征提取器"""
    
    def __init__(self, config: FeatureConfig):
        self.config = config
        self.scaler = None
        self.feature_columns = []
        
        logger.info("Feature extractor initialized")
    
    def extract_features(self, data: pd.DataFrame) -> pd.DataFrame:
        """提取所有特征"""
        df = data.copy()
        
        # 基础价格特征
        df = self._add_basic_features(df)
        
        # 技术指标特征
        if self.config.enable_trend_indicators:
            df = TechnicalIndicators.calculate_trend_indicators(df, self.config)
        
        if self.config.enable_momentum_indicators:
            df = TechnicalIndicators.calculate_momentum_indicators(df, self.config)
        
        if self.config.enable_volatility_indicators:
            df = TechnicalIndicators.calculate_volatility_indicators(df, self.config)
        
        if self.config.enable_volume_indicators:
            df = TechnicalIndicators.calculate_volume_indicators(df, self.config)
        
        # 形态识别特征
        if self.config.enable_candlestick_patterns:
            df = PatternRecognition.detect_candlestick_patterns(df)
        
        if self.config.enable_chart_patterns:
            df = PatternRecognition.detect_chart_patterns(df)
        
        # 高级特征
        if self.config.enable_fractal_features:
            df = AdvancedFeatures.calculate_fractal_features(df)
        
        if self.config.enable_fourier_features:
            df = AdvancedFeatures.calculate_fourier_features(df)
        
        # 时间特征
        df = self._add_time_features(df)
        
        # 处理缺失值
        df = df.fillna(method='ffill').fillna(0)
        
        # 记录特征列
        self.feature_columns = [col for col in df.columns if col not in ['open', 'high', 'low', 'close', 'volume']]
        
        logger.info(f"Extracted {len(self.feature_columns)} features")
        
        return df
    
    def _add_basic_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """添加基础价格特征"""
        # 价格变化
        df['returns'] = df['close'].pct_change()
        df['log_returns'] = np.log(df['close'] / df['close'].shift(1))
        
        # 价格相对位置
        df['high_low_ratio'] = df['high'] / df['low']
        df['close_open_ratio'] = df['close'] / df['open']
        
        # 振幅
        df['daily_range'] = (df['high'] - df['low']) / df['close']
        
        # 价格位置
        df['close_position'] = (df['close'] - df['low']) / (df['high'] - df['low'])
        
        # 滚动统计
        for window in [5, 10, 20]:
            df[f'returns_mean_{window}'] = df['returns'].rolling(window).mean()
            df[f'returns_std_{window}'] = df['returns'].rolling(window).std()
            df[f'returns_skew_{window}'] = df['returns'].rolling(window).skew()
            df[f'returns_kurt_{window}'] = df['returns'].rolling(window).kurt()
        
        return df
    
    def _add_time_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """添加时间特征"""
        if not isinstance(df.index, pd.DatetimeIndex):
            return df
        
        # 基础时间特征
        df['hour'] = df.index.hour
        df['day_of_week'] = df.index.dayofweek
        df['day_of_month'] = df.index.day
        df['month'] = df.index.month
        df['quarter'] = df.index.quarter
        
        # 周期性编码
        df['hour_sin'] = np.sin(2 * np.pi * df['hour'] / 24)
        df['hour_cos'] = np.cos(2 * np.pi * df['hour'] / 24)
        df['day_sin'] = np.sin(2 * np.pi * df['day_of_week'] / 7)
        df['day_cos'] = np.cos(2 * np.pi * df['day_of_week'] / 7)
        df['month_sin'] = np.sin(2 * np.pi * df['month'] / 12)
        df['month_cos'] = np.cos(2 * np.pi * df['month'] / 12)
        
        # 市场时间特征
        df['is_trading_day'] = (~df.index.to_series().dt.weekday.isin([5, 6])).astype(int)
        
        # 月末月初效应
        df['is_month_end'] = (df.index.day >= 25).astype(int)
        df['is_month_start'] = (df.index.day <= 5).astype(int)
        
        return df
    
    def create_sequences(self, df: pd.DataFrame, feature_cols: List[str] = None) -> Tuple[np.ndarray, np.ndarray]:
        """创建时间序列样本"""
        if feature_cols is None:
            feature_cols = self.feature_columns
        
        # 获取特征数据
        feature_data = df[feature_cols].values
        target_data = df['close'].values
        
        # 创建序列
        X, y = [], []
        for i in range(self.config.lookback_window, len(df) - self.config.prediction_window + 1):
            X.append(feature_data[i - self.config.lookback_window:i])
            y.append(target_data[i:i + self.config.prediction_window])
        
        return np.array(X), np.array(y)
    
    def normalize_features(self, df: pd.DataFrame, fit: bool = True) -> pd.DataFrame:
        """特征归一化"""
        if not self.config.normalize_features:
            return df
        
        from sklearn.preprocessing import StandardScaler, MinMaxScaler, RobustScaler
        
        # 选择归一化方法
        if self.config.scaling_method == "standard":
            scaler_class = StandardScaler
        elif self.config.scaling_method == "minmax":
            scaler_class = MinMaxScaler
        else:
            scaler_class = RobustScaler
        
        df_normalized = df.copy()
        
        # 对数值特征进行归一化
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        if 'close' in numeric_cols:
            numeric_cols.remove('close')  # 保留目标变量原始值
        
        if fit:
            self.scaler = scaler_class()
            df_normalized[numeric_cols] = self.scaler.fit_transform(df[numeric_cols])
        else:
            if self.scaler is not None:
                df_normalized[numeric_cols] = self.scaler.transform(df[numeric_cols])
        
        return df_normalized
    
    def get_feature_importance(self, model, feature_names: List[str] = None) -> Dict[str, float]:
        """获取特征重要性"""
        if feature_names is None:
            feature_names = self.feature_columns
        
        try:
            # 尝试获取特征重要性
            if hasattr(model, 'feature_importances_'):
                importances = model.feature_importances_
            elif hasattr(model, 'coef_'):
                importances = np.abs(model.coef_).flatten()
            else:
                logger.warning("Model does not support feature importance extraction")
                return {}
            
            # 创建重要性字典
            importance_dict = dict(zip(feature_names, importances))
            
            # 按重要性排序
            sorted_importance = dict(sorted(importance_dict.items(), key=lambda x: x[1], reverse=True))
            
            return sorted_importance
        
        except Exception as e:
            logger.error(f"Error extracting feature importance: {e}")
            return {}


def create_feature_extractor(config_dict: Dict[str, Any] = None) -> FeatureExtractor:
    """创建特征提取器"""
    if config_dict is None:
        config_dict = {}
    
    config = FeatureConfig(**config_dict)
    return FeatureExtractor(config)


# 特征工程工具函数
def analyze_feature_correlation(df: pd.DataFrame, threshold: float = 0.95) -> Dict[str, List[str]]:
    """分析特征相关性"""
    corr_matrix = df.corr().abs()
    
    # 找出高度相关的特征对
    high_corr_pairs = {}
    for i in range(len(corr_matrix.columns)):
        for j in range(i + 1, len(corr_matrix.columns)):
            if corr_matrix.iloc[i, j] > threshold:
                feature1 = corr_matrix.columns[i]
                feature2 = corr_matrix.columns[j]
                
                if feature1 not in high_corr_pairs:
                    high_corr_pairs[feature1] = []
                high_corr_pairs[feature1].append(feature2)
    
    return high_corr_pairs


def select_features_by_importance(df: pd.DataFrame, target: str, method: str = 'mutual_info', 
                                top_k: int = 50) -> List[str]:
    """基于重要性选择特征"""
    from sklearn.feature_selection import mutual_info_regression, SelectKBest, f_regression
    
    feature_cols = [col for col in df.columns if col != target]
    X = df[feature_cols].fillna(0)
    y = df[target]
    
    if method == 'mutual_info':
        selector = SelectKBest(score_func=mutual_info_regression, k=top_k)
    elif method == 'f_regression':
        selector = SelectKBest(score_func=f_regression, k=top_k)
    else:
        raise ValueError(f"Unknown feature selection method: {method}")
    
    X_selected = selector.fit_transform(X, y)
    selected_features = [feature_cols[i] for i in selector.get_support(indices=True)]
    
    return selected_features