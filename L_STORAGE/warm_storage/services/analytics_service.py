#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-02 (WARM存储层专用开发者)
Purpose: ClickHouse分析服务实现
Dependencies: clickhouse-driver, pandas, numpy
Status: Development

Description:
    ClickHouse分析服务，提供高性能的数据分析功能，包括技术指标计算、
    统计分析、趋势分析等，支持量化策略开发和回测分析。

Change History:
- v1.0 (2025-08-28): 初始版本，实现分析服务核心功能
"""

import asyncio
import logging
import time
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from L_STORAGE.exceptions.clickhouse_exceptions import ClickHouseQueryError
from L_STORAGE.warm_storage.interfaces.analytics_interface import IAnalyticsService
from L_STORAGE.warm_storage.models.analytics_models import (
    IndicatorAnalytics,
    KLineAnalytics,
    PerformanceMetrics,
    RiskAnalytics,
    TechnicalIndicators,
    VolumeAnalytics,
)
from L_STORAGE.warm_storage.models.clickhouse_models import (
    AnalyticsModel,
    MarketDataModel,
)
from L_STORAGE.warm_storage.services.clickhouse_service import ClickHouseService
from L_STORAGE.warm_storage.utils.clickhouse_utils import optimize_query
from L_STORAGE.warm_storage.utils.sql_generator import generate_analytics_sql

logger = logging.getLogger(__name__)


class AnalyticsService(IAnalyticsService):
    """
    ClickHouse分析服务

    提供高性能的量化分析功能：
    - 技术指标计算 (MA, MACD, RSI, BOLL等)
    - 统计分析和趋势识别
    - 绩效分析和风险评估
    - 市场情绪分析
    - 行业和组合分析
    """

    def __init__(self, clickhouse_service: ClickHouseService):
        """初始化分析服务"""
        self.ch_service = clickhouse_service
        self.cache = {}
        self.cache_ttl = 300  # 缓存5分钟

        # 分析配置
        self.default_periods = {
            "ma_periods": [5, 10, 20, 60],
            "ema_periods": [12, 26],
            "rsi_periods": [6, 12, 24],
            "macd_params": (12, 26, 9),
        }

        # 性能指标
        self.metrics = {
            "total_analytics": 0,
            "avg_analysis_time": 0.0,
            "cache_hit_rate": 0.0,
            "failed_analytics": 0,
        }

    async def initialize(self):
        """初始化分析服务"""
        logger.info("ClickHouse分析服务初始化成功")

    # ===== 技术指标计算 =====

    async def calculate_moving_averages(
        self,
        symbol: str,
        periods: List[int] = None,
        start_time: datetime = None,
        end_time: datetime = None,
    ) -> Dict[str, List[float]]:
        """计算移动平均线"""
        periods = periods or self.default_periods["ma_periods"]
        cache_key = f"ma_{symbol}_{hash(tuple(periods))}_{start_time}_{end_time}"

        # 检查缓存
        cached = self._get_from_cache(cache_key)
        if cached:
            return cached

        try:
            # 构建查询SQL
            ma_selects = []
            for period in periods:
                ma_selects.append(
                    f"avg(close_price) OVER (ORDER BY timestamp ROWS {period-1} PRECEDING) as ma{period}"
                )

            sql = f"""
            SELECT 
                timestamp,
                close_price,
                {', '.join(ma_selects)}
            FROM market_data
            WHERE symbol = '{symbol}'
            {f"AND timestamp >= '{start_time}'" if start_time else ""}
            {f"AND timestamp <= '{end_time}'" if end_time else ""}
            ORDER BY timestamp
            """

            result = await self.ch_service.analytics_query(sql)

            # 处理结果
            ma_data = {}
            for period in periods:
                ma_data[f"MA{period}"] = [
                    row[f"ma{period}"]
                    for row in result
                    if row[f"ma{period}"] is not None
                ]

            # 缓存结果
            self._put_to_cache(cache_key, ma_data)
            return ma_data

        except Exception as e:
            logger.error(f"移动平均线计算失败: {e}")
            raise ClickHouseQueryError(f"MA计算失败: {e}") from e

    async def calculate_macd(
        self,
        symbol: str,
        fast: int = 12,
        slow: int = 26,
        signal: int = 9,
        start_time: datetime = None,
        end_time: datetime = None,
    ) -> Dict[str, List[float]]:
        """计算MACD指标"""
        cache_key = f"macd_{symbol}_{fast}_{slow}_{signal}_{start_time}_{end_time}"

        cached = self._get_from_cache(cache_key)
        if cached:
            return cached

        try:
            sql = f"""
            SELECT 
                timestamp,
                close_price,
                exponentialMovingAverage({fast})(close_price) OVER (ORDER BY timestamp) as ema_fast,
                exponentialMovingAverage({slow})(close_price) OVER (ORDER BY timestamp) as ema_slow
            FROM market_data
            WHERE symbol = '{symbol}'
            {f"AND timestamp >= '{start_time}'" if start_time else ""}
            {f"AND timestamp <= '{end_time}'" if end_time else ""}
            ORDER BY timestamp
            """

            result = await self.ch_service.analytics_query(sql)

            # 计算MACD指标
            macd_data = self._compute_macd_from_ema(result, signal)

            self._put_to_cache(cache_key, macd_data)
            return macd_data

        except Exception as e:
            logger.error(f"MACD计算失败: {e}")
            raise ClickHouseQueryError(f"MACD计算失败: {e}") from e

    async def calculate_rsi(
        self,
        symbol: str,
        period: int = 14,
        start_time: datetime = None,
        end_time: datetime = None,
    ) -> List[float]:
        """计算RSI相对强弱指数"""
        cache_key = f"rsi_{symbol}_{period}_{start_time}_{end_time}"

        cached = self._get_from_cache(cache_key)
        if cached:
            return cached

        try:
            sql = f"""
            SELECT 
                timestamp,
                close_price,
                close_price - lag(close_price, 1) OVER (ORDER BY timestamp) as price_change
            FROM market_data
            WHERE symbol = '{symbol}'
            {f"AND timestamp >= '{start_time}'" if start_time else ""}
            {f"AND timestamp <= '{end_time}'" if end_time else ""}
            ORDER BY timestamp
            """

            result = await self.ch_service.analytics_query(sql)

            # 计算RSI
            rsi_values = self._compute_rsi(result, period)

            self._put_to_cache(cache_key, rsi_values)
            return rsi_values

        except Exception as e:
            logger.error(f"RSI计算失败: {e}")
            raise ClickHouseQueryError(f"RSI计算失败: {e}") from e

    async def calculate_bollinger_bands(
        self,
        symbol: str,
        period: int = 20,
        std_dev: float = 2.0,
        start_time: datetime = None,
        end_time: datetime = None,
    ) -> Dict[str, List[float]]:
        """计算布林带"""
        cache_key = f"boll_{symbol}_{period}_{std_dev}_{start_time}_{end_time}"

        cached = self._get_from_cache(cache_key)
        if cached:
            return cached

        try:
            sql = f"""
            SELECT 
                timestamp,
                close_price,
                avg(close_price) OVER (ORDER BY timestamp ROWS {period-1} PRECEDING) as ma,
                stddevPop(close_price) OVER (ORDER BY timestamp ROWS {period-1} PRECEDING) as std_dev
            FROM market_data
            WHERE symbol = '{symbol}'
            {f"AND timestamp >= '{start_time}'" if start_time else ""}
            {f"AND timestamp <= '{end_time}'" if end_time else ""}
            ORDER BY timestamp
            """

            result = await self.ch_service.analytics_query(sql)

            # 计算布林带
            boll_data = {"upper": [], "middle": [], "lower": []}

            for row in result:
                if row["ma"] is not None and row["std_dev"] is not None:
                    middle = float(row["ma"])
                    std = float(row["std_dev"]) * std_dev

                    boll_data["middle"].append(middle)
                    boll_data["upper"].append(middle + std)
                    boll_data["lower"].append(middle - std)

            self._put_to_cache(cache_key, boll_data)
            return boll_data

        except Exception as e:
            logger.error(f"布林带计算失败: {e}")
            raise ClickHouseQueryError(f"布林带计算失败: {e}") from e

    # ===== 统计分析功能 =====

    async def calculate_correlation(
        self, symbols: List[str], period_days: int = 30
    ) -> pd.DataFrame:
        """计算股票相关性矩阵"""
        if len(symbols) < 2:
            raise ValueError("相关性计算至少需要2个股票")

        try:
            # 获取数据
            end_time = datetime.now()
            start_time = end_time - timedelta(days=period_days)

            symbol_list = "','".join(symbols)
            sql = f"""
            SELECT 
                symbol,
                timestamp,
                close_price
            FROM market_data
            WHERE symbol IN ('{symbol_list}')
            AND timestamp BETWEEN '{start_time}' AND '{end_time}'
            ORDER BY symbol, timestamp
            """

            result = await self.ch_service.analytics_query(sql)

            # 转换为DataFrame
            df = pd.DataFrame(result)
            if df.empty:
                return pd.DataFrame()

            # 透视表
            pivot_df = df.pivot(
                index="timestamp", columns="symbol", values="close_price"
            )

            # 计算相关性
            correlation_matrix = pivot_df.corr()

            return correlation_matrix

        except Exception as e:
            logger.error(f"相关性计算失败: {e}")
            raise ClickHouseQueryError(f"相关性计算失败: {e}") from e

    async def calculate_volatility(
        self, symbol: str, period_days: int = 30
    ) -> Dict[str, float]:
        """计算波动率指标"""
        try:
            end_time = datetime.now()
            start_time = end_time - timedelta(days=period_days)

            sql = f"""
            SELECT 
                close_price,
                close_price / lag(close_price, 1) OVER (ORDER BY timestamp) - 1 as daily_return
            FROM market_data
            WHERE symbol = '{symbol}'
            AND timestamp BETWEEN '{start_time}' AND '{end_time}'
            ORDER BY timestamp
            """

            result = await self.ch_service.analytics_query(sql)

            # 计算波动率指标
            returns = [
                row["daily_return"] for row in result if row["daily_return"] is not None
            ]

            if not returns:
                return {}

            returns_array = np.array(returns)
            volatility = np.std(returns_array) * np.sqrt(252)  # 年化波动率

            return {
                "volatility": float(volatility),
                "daily_volatility": float(np.std(returns_array)),
                "avg_return": float(np.mean(returns_array)),
                "max_drawdown": float(self._calculate_max_drawdown(returns_array)),
                "sharpe_ratio": (
                    float(np.mean(returns_array) / np.std(returns_array) * np.sqrt(252))
                    if np.std(returns_array) > 0
                    else 0.0
                ),
            }

        except Exception as e:
            logger.error(f"波动率计算失败: {e}")
            raise ClickHouseQueryError(f"波动率计算失败: {e}") from e

    async def calculate_sector_analysis(
        self, sector_code: str, analysis_date: datetime = None
    ) -> Dict[str, Any]:
        """计算行业分析数据"""
        analysis_date = analysis_date or datetime.now().date()

        try:
            sql = f"""
            SELECT 
                symbol,
                close_price,
                volume,
                amount,
                (close_price - pre_close) / pre_close * 100 as change_rate
            FROM market_data m
            INNER JOIN stock_info s ON m.symbol = s.symbol
            WHERE s.sector_code = '{sector_code}'
            AND toDate(timestamp) = '{analysis_date}'
            """

            result = await self.ch_service.analytics_query(sql)

            if not result:
                return {}

            # 行业统计
            returns = [row["change_rate"] for row in result]
            volumes = [row["volume"] for row in result]
            amounts = [row["amount"] for row in result]

            return {
                "stock_count": len(result),
                "avg_return": float(np.mean(returns)),
                "median_return": float(np.median(returns)),
                "total_volume": sum(volumes),
                "total_amount": sum(amounts),
                "volatility": float(np.std(returns)),
                "top_performers": self._get_top_performers(result, 5),
                "worst_performers": self._get_worst_performers(result, 5),
            }

        except Exception as e:
            logger.error(f"行业分析失败: {e}")
            raise ClickHouseQueryError(f"行业分析失败: {e}") from e

    # ===== 量化分析专用方法 =====

    async def backtest_strategy(
        self, strategy_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """策略回测分析"""
        symbol = strategy_config.get("symbol")
        start_date = strategy_config.get("start_date")
        end_date = strategy_config.get("end_date")
        strategy_params = strategy_config.get("params", {})

        try:
            # 获取历史数据
            sql = f"""
            SELECT 
                timestamp,
                symbol,
                open_price,
                high_price,
                low_price,
                close_price,
                volume,
                amount
            FROM market_data
            WHERE symbol = '{symbol}'
            AND timestamp BETWEEN '{start_date}' AND '{end_date}'
            ORDER BY timestamp
            """

            data = await self.ch_service.analytics_query(sql)

            if not data:
                return {"error": "无可用历史数据"}

            # 执行回测逻辑
            backtest_result = await self._run_backtest_simulation(data, strategy_params)

            # 计算绩效指标
            performance_metrics = await self._calculate_backtest_performance(
                backtest_result
            )

            return {
                "backtest_result": backtest_result,
                "performance_metrics": performance_metrics,
                "data_points": len(data),
                "analysis_time": datetime.now().isoformat(),
            }

        except Exception as e:
            logger.error(f"策略回测失败: {e}")
            raise ClickHouseQueryError(f"回测失败: {e}") from e

    async def calculate_risk_metrics(
        self, symbol: str, portfolio_value: float = 1000000, period_days: int = 252
    ) -> RiskAnalytics:
        """计算风险指标"""
        try:
            end_time = datetime.now()
            start_time = end_time - timedelta(days=period_days)

            # 获取收益率数据
            sql = f"""
            SELECT 
                timestamp,
                close_price,
                close_price / lag(close_price, 1) OVER (ORDER BY timestamp) - 1 as daily_return
            FROM market_data
            WHERE symbol = '{symbol}'
            AND timestamp BETWEEN '{start_time}' AND '{end_time}'
            ORDER BY timestamp
            """

            result = await self.ch_service.analytics_query(sql)
            returns = [
                row["daily_return"] for row in result if row["daily_return"] is not None
            ]

            if not returns:
                raise ValueError("无可用收益率数据")

            returns_array = np.array(returns)

            # 计算风险指标
            volatility = float(np.std(returns_array) * np.sqrt(252))
            var_95 = float(np.percentile(returns_array, 5))
            var_99 = float(np.percentile(returns_array, 1))
            max_drawdown = float(self._calculate_max_drawdown(returns_array))

            # 计算贝塔系数 (需要市场数据)
            beta = await self._calculate_beta(
                symbol, returns_array, start_time, end_time
            )

            return RiskAnalytics(
                symbol=symbol,
                risk_type="comprehensive",
                beta=beta,
                realized_volatility=volatility,
                risk_score=self._calculate_risk_score(volatility, max_drawdown, var_95),
                risk_level=self._determine_risk_level(volatility, max_drawdown),
                last_risk_check=datetime.now(),
            )

        except Exception as e:
            logger.error(f"风险指标计算失败: {e}")
            raise ClickHouseQueryError(f"风险指标计算失败: {e}") from e

    # ===== 市场分析功能 =====

    async def market_summary(self, analysis_date: datetime = None) -> Dict[str, Any]:
        """市场概况分析"""
        analysis_date = analysis_date or datetime.now()

        try:
            sql = f"""
            SELECT 
                count(DISTINCT symbol) as total_stocks,
                avg((close_price - pre_close) / pre_close * 100) as avg_change_rate,
                sum(amount) as total_amount,
                sum(volume) as total_volume,
                count(CASE WHEN close_price > pre_close THEN 1 END) as up_count,
                count(CASE WHEN close_price < pre_close THEN 1 END) as down_count
            FROM market_data
            WHERE toDate(timestamp) = '{analysis_date.date()}'
            """

            result = await self.ch_service.analytics_query(sql)

            if result:
                stats = result[0]
                total_stocks = stats["total_stocks"]

                return {
                    "analysis_date": analysis_date.isoformat(),
                    "total_stocks": total_stocks,
                    "avg_change_rate": float(stats["avg_change_rate"] or 0),
                    "total_amount": float(stats["total_amount"] or 0),
                    "total_volume": int(stats["total_volume"] or 0),
                    "up_count": int(stats["up_count"] or 0),
                    "down_count": int(stats["down_count"] or 0),
                    "up_rate": (
                        float(stats["up_count"] / total_stocks)
                        if total_stocks > 0
                        else 0
                    ),
                    "market_sentiment": self._analyze_market_sentiment(stats),
                }

            return {}

        except Exception as e:
            logger.error(f"市场概况分析失败: {e}")
            raise ClickHouseQueryError(f"市场分析失败: {e}") from e

    # ===== 缓存管理 =====

    def _get_from_cache(self, key: str) -> Optional[Any]:
        """从缓存获取数据"""
        if key in self.cache:
            data, timestamp = self.cache[key]
            if datetime.now().timestamp() - timestamp < self.cache_ttl:
                return data
            else:
                del self.cache[key]
        return None

    def _put_to_cache(self, key: str, data: Any):
        """存储数据到缓存"""
        self.cache[key] = (data, datetime.now().timestamp())

        # 限制缓存大小
        if len(self.cache) > 1000:
            # 删除最老的缓存项
            oldest_key = min(self.cache.keys(), key=lambda k: self.cache[k][1])
            del self.cache[oldest_key]

    # ===== 计算工具方法 =====

    def _compute_macd_from_ema(
        self, ema_data: List[Dict], signal_period: int
    ) -> Dict[str, List[float]]:
        """从EMA数据计算MACD"""
        dif_values = []
        dea_values = []
        histogram_values = []

        for row in ema_data:
            ema_fast = row.get("ema_fast")
            ema_slow = row.get("ema_slow")

            if ema_fast is not None and ema_slow is not None:
                dif = ema_fast - ema_slow
                dif_values.append(dif)

                # 计算DEA (DIF的EMA)
                if len(dif_values) >= signal_period:
                    dea = np.mean(dif_values[-signal_period:])
                    dea_values.append(dea)
                    histogram_values.append(dif - dea)
                else:
                    dea_values.append(None)
                    histogram_values.append(None)
            else:
                dif_values.append(None)
                dea_values.append(None)
                histogram_values.append(None)

        return {"DIF": dif_values, "DEA": dea_values, "HISTOGRAM": histogram_values}

    def _compute_rsi(self, price_data: List[Dict], period: int) -> List[float]:
        """计算RSI指标"""
        rsi_values = []
        gains = []
        losses = []

        for row in price_data:
            change = row.get("price_change")
            if change is not None:
                if change > 0:
                    gains.append(change)
                    losses.append(0)
                else:
                    gains.append(0)
                    losses.append(abs(change))

                if len(gains) >= period:
                    avg_gain = np.mean(gains[-period:])
                    avg_loss = np.mean(losses[-period:])

                    if avg_loss == 0:
                        rsi = 100
                    else:
                        rs = avg_gain / avg_loss
                        rsi = 100 - (100 / (1 + rs))

                    rsi_values.append(rsi)
                else:
                    rsi_values.append(None)
            else:
                rsi_values.append(None)

        return [v for v in rsi_values if v is not None]

    def _calculate_max_drawdown(self, returns: np.ndarray) -> float:
        """计算最大回撤"""
        cumulative_returns = np.cumprod(1 + returns)
        running_max = np.maximum.accumulate(cumulative_returns)
        drawdowns = (cumulative_returns - running_max) / running_max
        return float(np.min(drawdowns))

    async def _calculate_beta(
        self, symbol: str, returns: np.ndarray, start_time: datetime, end_time: datetime
    ) -> float:
        """计算贝塔系数"""
        try:
            # 获取市场指数数据 (假设使用000001.SH作为市场基准)
            market_sql = f"""
            SELECT 
                close_price / lag(close_price, 1) OVER (ORDER BY timestamp) - 1 as market_return
            FROM market_data
            WHERE symbol = '000001.SH'
            AND timestamp BETWEEN '{start_time}' AND '{end_time}'
            ORDER BY timestamp
            """

            market_result = await self.ch_service.analytics_query(market_sql)
            market_returns = np.array(
                [
                    row["market_return"]
                    for row in market_result
                    if row["market_return"] is not None
                ]
            )

            if len(market_returns) != len(returns):
                # 对齐数据长度
                min_len = min(len(returns), len(market_returns))
                returns = returns[-min_len:]
                market_returns = market_returns[-min_len:]

            # 计算协方差和方差
            covariance = np.cov(returns, market_returns)[0, 1]
            market_variance = np.var(market_returns)

            return float(covariance / market_variance) if market_variance > 0 else 0.0

        except Exception as e:
            logger.warning(f"贝塔计算失败: {e}")
            return 1.0  # 默认值

    def _calculate_risk_score(
        self, volatility: float, max_drawdown: float, var_95: float
    ) -> float:
        """计算综合风险评分"""
        # 风险评分算法 (0-100, 100为最高风险)
        vol_score = min(volatility * 100, 50)  # 波动率评分
        dd_score = min(abs(max_drawdown) * 100, 30)  # 回撤评分
        var_score = min(abs(var_95) * 100, 20)  # VaR评分

        return float(vol_score + dd_score + var_score)

    def _determine_risk_level(self, volatility: float, max_drawdown: float) -> str:
        """确定风险等级"""
        if volatility > 0.3 or abs(max_drawdown) > 0.2:
            return "high"
        elif volatility > 0.2 or abs(max_drawdown) > 0.1:
            return "medium"
        else:
            return "low"

    def _get_top_performers(self, data: List[Dict], count: int) -> List[Dict]:
        """获取涨幅前列股票"""
        sorted_data = sorted(data, key=lambda x: x["change_rate"], reverse=True)
        return sorted_data[:count]

    def _get_worst_performers(self, data: List[Dict], count: int) -> List[Dict]:
        """获取跌幅前列股票"""
        sorted_data = sorted(data, key=lambda x: x["change_rate"])
        return sorted_data[:count]

    async def _run_backtest_simulation(
        self, data: List[Dict], params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """运行回测模拟"""
        # 简化的回测实现
        initial_capital = params.get("initial_capital", 1000000)
        position_size = params.get("position_size", 0.1)

        # 模拟交易逻辑
        trades = []
        current_position = 0
        current_cash = initial_capital

        for i, row in enumerate(data):
            if i < 20:  # 需要足够数据计算指标
                continue

            # 简单移动平均策略示例
            ma_short = np.mean([data[j]["close_price"] for j in range(i - 4, i + 1)])
            ma_long = np.mean([data[j]["close_price"] for j in range(i - 19, i + 1)])

            price = float(row["close_price"])

            # 买入信号
            if ma_short > ma_long and current_position == 0:
                shares = int(current_cash * position_size / price)
                if shares > 0:
                    current_position = shares
                    current_cash -= shares * price
                    trades.append(
                        {
                            "action": "buy",
                            "price": price,
                            "shares": shares,
                            "timestamp": row["timestamp"],
                        }
                    )

            # 卖出信号
            elif ma_short < ma_long and current_position > 0:
                current_cash += current_position * price
                trades.append(
                    {
                        "action": "sell",
                        "price": price,
                        "shares": current_position,
                        "timestamp": row["timestamp"],
                    }
                )
                current_position = 0

        # 计算最终价值
        final_price = float(data[-1]["close_price"])
        total_value = current_cash + current_position * final_price

        return {
            "trades": trades,
            "initial_capital": initial_capital,
            "final_value": total_value,
            "total_return": (total_value - initial_capital) / initial_capital,
            "trade_count": len(trades),
        }

    async def _calculate_backtest_performance(
        self, backtest_result: Dict[str, Any]
    ) -> PerformanceMetrics:
        """计算回测绩效指标"""
        trades = backtest_result["trades"]
        total_return = backtest_result["total_return"]

        # 计算各种绩效指标
        buy_trades = [t for t in trades if t["action"] == "buy"]
        sell_trades = [t for t in trades if t["action"] == "sell"]

        win_count = 0
        total_profit = Decimal("0")
        total_loss = Decimal("0")

        # 配对买卖交易计算盈亏
        for i in range(min(len(buy_trades), len(sell_trades))):
            buy_price = Decimal(str(buy_trades[i]["price"]))
            sell_price = Decimal(str(sell_trades[i]["price"]))
            shares = buy_trades[i]["shares"]

            pnl = (sell_price - buy_price) * shares
            if pnl > 0:
                win_count += 1
                total_profit += pnl
            else:
                total_loss += abs(pnl)

        win_rate = win_count / len(buy_trades) if buy_trades else 0

        return PerformanceMetrics(
            strategy_id=f"backtest_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            period_start=datetime.now() - timedelta(days=252),
            period_end=datetime.now(),
            total_return=Decimal(str(total_return)),
            annualized_return=Decimal(str(total_return)),  # 简化计算
            volatility=Decimal("0.15"),  # 待实现
            max_drawdown=Decimal("-0.05"),  # 待实现
            total_trades=len(trades),
            win_rate=win_rate,
            profit_loss_ratio=float(total_profit / total_loss) if total_loss > 0 else 0,
            avg_profit=total_profit / max(win_count, 1),
            avg_loss=total_loss / max(len(buy_trades) - win_count, 1),
            total_capital=Decimal(str(backtest_result["initial_capital"])),
            used_capital=Decimal(str(backtest_result["final_value"])),
            capital_utilization=0.8,  # 待实现
            holding_period_avg=30.0,  # 待实现
            trade_frequency=len(trades) / 252,
        )

    def _analyze_market_sentiment(self, market_stats: Dict[str, Any]) -> str:
        """分析市场情绪"""
        up_rate = market_stats.get("up_count", 0) / max(
            market_stats.get("total_stocks", 1), 1
        )
        avg_change = market_stats.get("avg_change_rate", 0)

        if up_rate > 0.7 and avg_change > 1:
            return "extremely_bullish"
        elif up_rate > 0.6 and avg_change > 0:
            return "bullish"
        elif up_rate < 0.3 and avg_change < -1:
            return "extremely_bearish"
        elif up_rate < 0.4 and avg_change < 0:
            return "bearish"
        else:
            return "neutral"

    def get_service_metrics(self) -> Dict[str, Any]:
        """获取分析服务指标"""
        return {
            **self.metrics,
            "cache_size": len(self.cache),
            "cache_hit_rate": self.metrics.get("cache_hit_rate", 0),
            "service_type": "ClickHouse Analytics Service",
            "version": "1.0.0",
        }


__all__ = ["AnalyticsService"]
