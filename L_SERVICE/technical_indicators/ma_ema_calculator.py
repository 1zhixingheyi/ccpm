#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MA/EMA技术指标计算模块

使用第三方库实现技术指标计算服务，
补充CSV清单中"无专门接口"的技术指标数据内容。

支持的第三方库:
- pandas-ta: 主推，功能强大易用
- TA-Lib: 经典技术分析库  
- tulipy: 轻量级技术指标库

Author: 量化交易系统开发团队
Date: 2025-09-03
Version: 2.0 
Purpose: 使用成熟第三方库实现MA/EMA技术指标计算
"""

import pandas as pd
import numpy as np
from typing import Union, List, Dict, Optional
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

# 尝试导入第三方技术指标库
try:
    import pandas_ta as ta
    PANDAS_TA_AVAILABLE = True
    logger.info("✅ pandas-ta库已加载")
except ImportError:
    PANDAS_TA_AVAILABLE = False
    logger.warning("⚠️ pandas-ta库未安装")

try:
    import talib
    TALIB_AVAILABLE = True
    logger.info("✅ TA-Lib库已加载")
except ImportError:
    TALIB_AVAILABLE = False
    logger.warning("⚠️ TA-Lib库未安装")

try:
    import tulipy as ti
    TULIPY_AVAILABLE = True
    logger.info("✅ tulipy库已加载")
except ImportError:
    TULIPY_AVAILABLE = False
    logger.warning("⚠️ tulipy库未安装")

class MAEMACalculator:
    """MA/EMA技术指标计算器"""
    
    def __init__(self):
        self.name = "MA/EMA技术指标计算器"
        self.version = "1.0"
        
    def calculate_sma(self, data: Union[pd.Series, List[float]], period: int) -> pd.Series:
        """
        计算简单移动平均线 (Simple Moving Average, SMA)
        
        Args:
            data: 价格数据序列
            period: 移动平均周期
            
        Returns:
            pd.Series: SMA计算结果
        """
        try:
            if isinstance(data, list):
                data = pd.Series(data)
            
            if len(data) < period:
                logger.warning(f"数据长度({len(data)})小于周期({period})")
                return pd.Series([np.nan] * len(data))
            
            sma = data.rolling(window=period, min_periods=period).mean()
            logger.info(f"✅ SMA{period}计算完成，数据点: {len(sma.dropna())}")
            return sma
            
        except Exception as e:
            logger.error(f"❌ SMA计算失败: {e}")
            return pd.Series([np.nan] * len(data))
    
    def calculate_ema(self, data: Union[pd.Series, List[float]], period: int, 
                     adjust: bool = True) -> pd.Series:
        """
        计算指数移动平均线 (Exponential Moving Average, EMA)
        
        Args:
            data: 价格数据序列
            period: 移动平均周期
            adjust: 是否使用调整计算方法
            
        Returns:
            pd.Series: EMA计算结果
        """
        try:
            if isinstance(data, list):
                data = pd.Series(data)
            
            if len(data) < period:
                logger.warning(f"数据长度({len(data)})小于周期({period})")
                return pd.Series([np.nan] * len(data))
            
            # 计算平滑系数
            alpha = 2.0 / (period + 1)
            
            if adjust:
                # 使用pandas内置EMA计算
                ema = data.ewm(span=period, adjust=True).mean()
            else:
                # 手动计算EMA
                ema = pd.Series(index=data.index, dtype=float)
                ema.iloc[0] = data.iloc[0]  # 第一个值
                
                for i in range(1, len(data)):
                    ema.iloc[i] = alpha * data.iloc[i] + (1 - alpha) * ema.iloc[i-1]
            
            logger.info(f"✅ EMA{period}计算完成，数据点: {len(ema.dropna())}")
            return ema
            
        except Exception as e:
            logger.error(f"❌ EMA计算失败: {e}")
            return pd.Series([np.nan] * len(data))
    
    def calculate_multiple_ma(self, data: Union[pd.Series, List[float]], 
                            periods: List[int] = [5, 10, 20, 30, 60]) -> pd.DataFrame:
        """
        计算多周期移动平均线
        
        Args:
            data: 价格数据序列
            periods: 移动平均周期列表
            
        Returns:
            pd.DataFrame: 多周期MA结果
        """
        try:
            if isinstance(data, list):
                data = pd.Series(data)
            
            result = pd.DataFrame(index=data.index)
            result['price'] = data
            
            for period in periods:
                result[f'MA{period}'] = self.calculate_sma(data, period)
                result[f'EMA{period}'] = self.calculate_ema(data, period)
            
            logger.info(f"✅ 多周期MA/EMA计算完成，周期: {periods}")
            return result
            
        except Exception as e:
            logger.error(f"❌ 多周期MA/EMA计算失败: {e}")
            return pd.DataFrame()
    
    def calculate_ma_signals(self, data: Union[pd.Series, List[float]], 
                           short_period: int = 5, long_period: int = 20) -> pd.DataFrame:
        """
        计算MA金叉死叉信号
        
        Args:
            data: 价格数据序列
            short_period: 短期MA周期
            long_period: 长期MA周期
            
        Returns:
            pd.DataFrame: MA信号结果
        """
        try:
            if isinstance(data, list):
                data = pd.Series(data)
            
            result = pd.DataFrame(index=data.index)
            result['price'] = data
            result[f'MA{short_period}'] = self.calculate_sma(data, short_period)
            result[f'MA{long_period}'] = self.calculate_sma(data, long_period)
            
            # 计算MA差值
            result['MA_diff'] = result[f'MA{short_period}'] - result[f'MA{long_period}']
            result['MA_diff_prev'] = result['MA_diff'].shift(1)
            
            # 生成交易信号
            result['signal'] = 0  # 默认无信号
            result.loc[(result['MA_diff'] > 0) & (result['MA_diff_prev'] <= 0), 'signal'] = 1  # 金叉买入
            result.loc[(result['MA_diff'] < 0) & (result['MA_diff_prev'] >= 0), 'signal'] = -1  # 死叉卖出
            
            # 计算信号统计
            golden_crosses = len(result[result['signal'] == 1])
            death_crosses = len(result[result['signal'] == -1])
            
            logger.info(f"✅ MA信号计算完成，金叉: {golden_crosses}, 死叉: {death_crosses}")
            return result
            
        except Exception as e:
            logger.error(f"❌ MA信号计算失败: {e}")
            return pd.DataFrame()
    
    def calculate_ema_signals(self, data: Union[pd.Series, List[float]], 
                            short_period: int = 12, long_period: int = 26) -> pd.DataFrame:
        """
        计算EMA金叉死叉信号
        
        Args:
            data: 价格数据序列
            short_period: 短期EMA周期
            long_period: 长期EMA周期
            
        Returns:
            pd.DataFrame: EMA信号结果
        """
        try:
            if isinstance(data, list):
                data = pd.Series(data)
            
            result = pd.DataFrame(index=data.index)
            result['price'] = data
            result[f'EMA{short_period}'] = self.calculate_ema(data, short_period)
            result[f'EMA{long_period}'] = self.calculate_ema(data, long_period)
            
            # 计算EMA差值
            result['EMA_diff'] = result[f'EMA{short_period}'] - result[f'EMA{long_period}']
            result['EMA_diff_prev'] = result['EMA_diff'].shift(1)
            
            # 生成交易信号
            result['signal'] = 0  # 默认无信号
            result.loc[(result['EMA_diff'] > 0) & (result['EMA_diff_prev'] <= 0), 'signal'] = 1  # 金叉买入
            result.loc[(result['EMA_diff'] < 0) & (result['EMA_diff_prev'] >= 0), 'signal'] = -1  # 死叉卖出
            
            # 计算信号统计
            golden_crosses = len(result[result['signal'] == 1])
            death_crosses = len(result[result['signal'] == -1])
            
            logger.info(f"✅ EMA信号计算完成，金叉: {golden_crosses}, 死叉: {death_crosses}")
            return result
            
        except Exception as e:
            logger.error(f"❌ EMA信号计算失败: {e}")
            return pd.DataFrame()
    
    def get_latest_indicators(self, data: Union[pd.Series, List[float]], 
                            periods: List[int] = [5, 10, 20]) -> Dict:
        """
        获取最新的技术指标值
        
        Args:
            data: 价格数据序列
            periods: 计算周期列表
            
        Returns:
            Dict: 最新指标值字典
        """
        try:
            if isinstance(data, list):
                data = pd.Series(data)
            
            if len(data) == 0:
                return {}
            
            latest_price = data.iloc[-1]
            result = {
                'latest_price': latest_price,
                'update_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'data_points': len(data),
                'ma_indicators': {},
                'ema_indicators': {}
            }
            
            for period in periods:
                # 计算MA
                ma_series = self.calculate_sma(data, period)
                if not ma_series.empty and not pd.isna(ma_series.iloc[-1]):
                    result['ma_indicators'][f'MA{period}'] = {
                        'value': round(ma_series.iloc[-1], 4),
                        'vs_price': round((latest_price - ma_series.iloc[-1]) / ma_series.iloc[-1] * 100, 2)
                    }
                
                # 计算EMA
                ema_series = self.calculate_ema(data, period)
                if not ema_series.empty and not pd.isna(ema_series.iloc[-1]):
                    result['ema_indicators'][f'EMA{period}'] = {
                        'value': round(ema_series.iloc[-1], 4),
                        'vs_price': round((latest_price - ema_series.iloc[-1]) / ema_series.iloc[-1] * 100, 2)
                    }
            
            logger.info(f"✅ 最新技术指标获取完成，价格: {latest_price}")
            return result
            
        except Exception as e:
            logger.error(f"❌ 最新技术指标获取失败: {e}")
            return {}

class TechnicalIndicatorService:
    """技术指标服务类 - 对外统一接口"""
    
    def __init__(self):
        self.calculator = MAEMACalculator()
        
    async def calculate_ma_ema(self, symbol: str, price_data: List[float], 
                             periods: List[int] = [5, 10, 20, 30]) -> Dict:
        """
        异步计算MA/EMA技术指标
        
        Args:
            symbol: 股票代码
            price_data: 价格数据列表
            periods: 计算周期
            
        Returns:
            Dict: 计算结果
        """
        try:
            logger.info(f"开始计算 {symbol} 的MA/EMA指标")
            
            # 转换为pandas Series
            price_series = pd.Series(price_data)
            
            # 计算多周期指标
            indicators_df = self.calculator.calculate_multiple_ma(price_series, periods)
            
            # 计算MA信号
            ma_signals = self.calculator.calculate_ma_signals(price_series, 5, 20)
            
            # 计算EMA信号  
            ema_signals = self.calculator.calculate_ema_signals(price_series, 12, 26)
            
            # 获取最新指标值
            latest_indicators = self.calculator.get_latest_indicators(price_series, periods)
            
            result = {
                'symbol': symbol,
                'calculation_time': datetime.now().isoformat(),
                'data_length': len(price_data),
                'periods': periods,
                'latest_indicators': latest_indicators,
                'ma_signals_summary': {
                    'total_signals': len(ma_signals[ma_signals['signal'] != 0]),
                    'buy_signals': len(ma_signals[ma_signals['signal'] == 1]),
                    'sell_signals': len(ma_signals[ma_signals['signal'] == -1])
                },
                'ema_signals_summary': {
                    'total_signals': len(ema_signals[ema_signals['signal'] != 0]),
                    'buy_signals': len(ema_signals[ema_signals['signal'] == 1]),
                    'sell_signals': len(ema_signals[ema_signals['signal'] == -1])
                }
            }
            
            logger.info(f"✅ {symbol} MA/EMA指标计算完成")
            return result
            
        except Exception as e:
            logger.error(f"❌ {symbol} MA/EMA指标计算失败: {e}")
            return {'error': str(e), 'symbol': symbol}

# 全局实例
technical_service = TechnicalIndicatorService()

# 对外接口函数
async def get_ma_ema_indicators(symbol: str, price_data: List[float], 
                              periods: List[int] = None) -> Dict:
    """
    获取MA/EMA技术指标 - 对外统一接口
    
    这个接口补充了CSV清单中"MA/EMA技术指标"数据内容，
    因为原清单标注为"无专门接口"，所以通过自研实现。
    
    Args:
        symbol: 股票代码
        price_data: 价格数据列表
        periods: 计算周期，默认[5, 10, 20, 30]
        
    Returns:
        Dict: 技术指标计算结果
    """
    if periods is None:
        periods = [5, 10, 20, 30]
        
    return await technical_service.calculate_ma_ema(symbol, price_data, periods)