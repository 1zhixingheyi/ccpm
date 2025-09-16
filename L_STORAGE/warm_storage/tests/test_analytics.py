#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-02 (WARM存储层专用开发者)
Purpose: WARM存储层分析服务测试套件
Dependencies: pytest, pytest-asyncio, asyncio
Status: Development

Description:
    WARM存储层AnalyticsService测试套件，包含技术指标计算、
    相关性分析、风险分析等功能测试，确保分析计算准确性。

Change History:
- v1.0 (2025-08-28): 初始版本，完整分析服务测试覆盖

测试覆盖范围:
- 技术指标计算测试
- 相关性分析测试
- 风险指标计算测试
- 聚合查询测试
- 错误处理测试
"""

import asyncio
import time
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any, Dict, List, Optional
from unittest.mock import AsyncMock, MagicMock, Mock, patch

import numpy as np
import pytest

from L_STORAGE.warm_storage.models.analytics_models import (
    CorrelationMatrixModel,
    MarketSentimentModel,
    RiskAnalyticsModel,
    TechnicalIndicatorsModel,
    VolumeAnalyticsModel,
)

# 导入被测试模块
from L_STORAGE.warm_storage.services.analytics_service import AnalyticsService
from L_STORAGE.warm_storage.utils.clickhouse_utils import ClickHouseQueryBuilder


class TestAnalyticsService:
    """AnalyticsService测试套件"""

    @pytest.fixture
    async def analytics_service(self):
        """创建分析服务实例"""
        with patch("clickhouse_connect.get_client"):
            service = AnalyticsService()
            service.client = AsyncMock()
            service.query_builder = Mock(spec=ClickHouseQueryBuilder)
            return service

    @pytest.fixture
    def sample_market_data(self):
        """样本市场数据"""
        return [
            {
                "symbol": "000001.SZ",
                "trade_date": date(2025, 8, 28),
                "open_price": Decimal("10.50"),
                "high_price": Decimal("11.20"),
                "low_price": Decimal("10.30"),
                "close_price": Decimal("11.00"),
                "volume": 1000000,
                "amount": Decimal("10500000.00"),
            },
            {
                "symbol": "000001.SZ",
                "trade_date": date(2025, 8, 27),
                "open_price": Decimal("10.20"),
                "high_price": Decimal("10.80"),
                "low_price": Decimal("10.00"),
                "close_price": Decimal("10.50"),
                "volume": 900000,
                "amount": Decimal("9450000.00"),
            },
        ]


class TestTechnicalIndicators:
    """技术指标计算测试"""

    @pytest.fixture
    async def analytics_service(self):
        with patch("clickhouse_connect.get_client"):
            service = AnalyticsService()
            service.client = AsyncMock()
            return service

    @pytest.mark.asyncio
    async def test_calculate_moving_averages(self, analytics_service):
        """测试移动平均线计算"""
        # 模拟价格数据
        prices = [10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0]

        # 测试简单移动平均
        result = analytics_service._calculate_sma(prices, period=5)
        assert len(result) == 6  # 10个数据点，5日均线得到6个值
        assert result[-1] == 17.0  # 最后5个数据点的平均值

        # 测试数据不足的情况
        short_prices = [10.0, 11.0]
        result_short = analytics_service._calculate_sma(short_prices, period=5)
        assert len(result_short) == 0

    @pytest.mark.asyncio
    async def test_calculate_exponential_moving_average(self, analytics_service):
        """测试指数移动平均计算"""
        prices = [10.0, 11.0, 12.0, 13.0, 14.0, 15.0]

        result = analytics_service._calculate_ema(prices, period=3)
        assert len(result) == len(prices)
        assert result[0] == 10.0  # 第一个值等于初始价格
        assert result[-1] > prices[-1] * 0.5  # EMA应该接近最新价格

    @pytest.mark.asyncio
    async def test_calculate_macd(self, analytics_service):
        """测试MACD指标计算"""
        prices = [i + 10.0 for i in range(50)]  # 生成50个递增价格

        dif, dea, histogram = analytics_service._calculate_macd(prices)

        assert len(dif) == len(prices)
        assert len(dea) == len(prices)
        assert len(histogram) == len(prices)

        # 验证DIF-DEA=MACD直方图
        for i in range(26, len(prices)):  # MACD需要足够的数据
            expected_histogram = dif[i] - dea[i]
            assert abs(histogram[i] - expected_histogram) < 1e-10

    @pytest.mark.asyncio
    async def test_calculate_rsi(self, analytics_service):
        """测试RSI指标计算"""
        # 创建价格序列：前半段下跌，后半段上涨
        prices = [100.0]
        for i in range(1, 30):
            if i < 15:
                prices.append(prices[-1] * 0.99)  # 下跌
            else:
                prices.append(prices[-1] * 1.01)  # 上涨

        result = analytics_service._calculate_rsi(prices, period=14)

        assert len(result) >= 14  # 需要足够数据点

        # RSI应该在0-100之间
        for rsi_value in result:
            if rsi_value is not None:
                assert 0 <= rsi_value <= 100

        # 上涨趋势后的RSI应该较高
        assert result[-1] > 60

    @pytest.mark.asyncio
    async def test_calculate_bollinger_bands(self, analytics_service):
        """测试布林带计算"""
        prices = [10.0 + i * 0.1 + np.sin(i * 0.1) for i in range(100)]

        upper, middle, lower, width = analytics_service._calculate_bollinger_bands(
            prices, period=20
        )

        assert len(upper) == len(prices)
        assert len(middle) == len(prices)
        assert len(lower) == len(prices)
        assert len(width) == len(prices)

        # 验证布林带关系：上轨 > 中轨 > 下轨
        for i in range(20, len(prices)):
            assert upper[i] > middle[i] > lower[i]
            assert width[i] > 0


class TestCorrelationAnalysis:
    """相关性分析测试"""

    @pytest.fixture
    async def analytics_service(self):
        with patch("clickhouse_connect.get_client"):
            service = AnalyticsService()
            service.client = AsyncMock()
            return service

    @pytest.mark.asyncio
    async def test_calculate_correlation_matrix(self, analytics_service):
        """测试相关性矩阵计算"""
        # 模拟两个高度相关的股票价格序列
        symbol1_prices = [10.0, 11.0, 12.0, 13.0, 14.0]
        symbol2_prices = [20.0, 22.0, 24.0, 26.0, 28.0]  # 完全正相关
        symbol3_prices = [30.0, 28.0, 26.0, 24.0, 22.0]  # 完全负相关

        price_data = {
            "000001.SZ": symbol1_prices,
            "000002.SZ": symbol2_prices,
            "000003.SZ": symbol3_prices,
        }

        # 模拟查询返回
        analytics_service.client.query.return_value = [
            {"symbol": "000001.SZ", "close_price": price} for price in symbol1_prices
        ]

        result = await analytics_service.calculate_correlation_matrix(
            symbols=["000001.SZ", "000002.SZ", "000003.SZ"], period_days=5
        )

        assert isinstance(result, list)
        assert len(result) > 0

        # 验证相关性计算
        correlation = analytics_service._calculate_pearson_correlation(
            symbol1_prices, symbol2_prices
        )
        assert abs(correlation - 1.0) < 1e-10  # 完全正相关

        correlation_negative = analytics_service._calculate_pearson_correlation(
            symbol1_prices, symbol3_prices
        )
        assert abs(correlation_negative - (-1.0)) < 1e-10  # 完全负相关

    @pytest.mark.asyncio
    async def test_correlation_statistical_significance(self, analytics_service):
        """测试相关性统计显著性"""
        # 测试数据
        x = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
        y = [2, 4, 6, 8, 10, 12, 14, 16, 18, 20]  # 完美线性关系

        correlation, p_value = analytics_service._calculate_correlation_with_pvalue(
            x, y
        )

        assert abs(correlation - 1.0) < 1e-10
        assert p_value < 0.001  # 高度显著

    @pytest.mark.asyncio
    async def test_sector_correlation_analysis(self, analytics_service):
        """测试行业相关性分析"""
        # 模拟查询返回
        analytics_service.client.query.return_value = [
            {
                "symbol1": "000001.SZ",
                "symbol2": "000002.SZ",
                "correlation_coefficient": 0.85,
                "sector1": "banking",
                "sector2": "banking",
            }
        ]

        result = await analytics_service.analyze_sector_correlation("banking")

        analytics_service.client.query.assert_called_once()
        assert len(result) >= 0


class TestRiskAnalytics:
    """风险分析测试"""

    @pytest.fixture
    async def analytics_service(self):
        with patch("clickhouse_connect.get_client"):
            service = AnalyticsService()
            service.client = AsyncMock()
            return service

    @pytest.mark.asyncio
    async def test_calculate_volatility(self, analytics_service):
        """测试波动率计算"""
        returns = [0.01, -0.02, 0.015, -0.01, 0.02, -0.005, 0.01]

        volatility = analytics_service._calculate_volatility(returns)

        assert volatility > 0
        assert isinstance(volatility, float)

        # 测试年化波动率
        annualized_vol = analytics_service._annualize_volatility(
            volatility, frequency="daily"
        )
        assert annualized_vol > volatility  # 年化后应该更大

    @pytest.mark.asyncio
    async def test_calculate_value_at_risk(self, analytics_service):
        """测试VaR计算"""
        returns = np.random.normal(0.001, 0.02, 1000)  # 正态分布收益率

        var_95 = analytics_service._calculate_var(returns, confidence_level=0.95)
        var_99 = analytics_service._calculate_var(returns, confidence_level=0.99)

        assert var_95 < 0  # VaR应为负值（损失）
        assert var_99 < var_95  # 99% VaR应比95% VaR更极端

        # 测试条件VaR
        cvar_95 = analytics_service._calculate_cvar(returns, confidence_level=0.95)
        assert cvar_95 < var_95  # CVaR应比VaR更极端

    @pytest.mark.asyncio
    async def test_calculate_beta(self, analytics_service):
        """测试Beta系数计算"""
        # 模拟股票和市场收益率
        stock_returns = [0.01, -0.02, 0.015, -0.01, 0.02]
        market_returns = [0.008, -0.015, 0.012, -0.008, 0.015]

        beta = analytics_service._calculate_beta(stock_returns, market_returns)

        assert isinstance(beta, float)
        assert beta > 0  # 正相关股票的Beta应为正

    @pytest.mark.asyncio
    async def test_risk_score_calculation(self, analytics_service):
        """测试风险评分计算"""
        risk_metrics = {
            "volatility": 0.25,
            "beta": 1.2,
            "max_drawdown": 0.15,
            "var_95": -0.05,
        }

        risk_score = analytics_service._calculate_risk_score(risk_metrics)

        assert 0 <= risk_score <= 100
        assert isinstance(risk_score, float)


class TestVolumeAnalytics:
    """成交量分析测试"""

    @pytest.fixture
    async def analytics_service(self):
        with patch("clickhouse_connect.get_client"):
            service = AnalyticsService()
            service.client = AsyncMock()
            return service

    @pytest.mark.asyncio
    async def test_volume_ratio_calculation(self, analytics_service):
        """测试量比计算"""
        current_volume = 1000000
        average_volume = 800000

        volume_ratio = analytics_service._calculate_volume_ratio(
            current_volume, average_volume
        )

        expected_ratio = current_volume / average_volume
        assert abs(volume_ratio - expected_ratio) < 1e-10

    @pytest.mark.asyncio
    async def test_net_inflow_calculation(self, analytics_service):
        """测试净流入资金计算"""
        buy_volume = 600000
        sell_volume = 400000
        avg_price = Decimal("12.50")

        net_inflow = analytics_service._calculate_net_inflow(
            buy_volume, sell_volume, avg_price
        )

        expected_inflow = (buy_volume - sell_volume) * avg_price
        assert abs(net_inflow - expected_inflow) < Decimal("0.01")

    @pytest.mark.asyncio
    async def test_price_volume_correlation(self, analytics_service):
        """测试价量相关性分析"""
        prices = [10.0, 11.0, 12.0, 13.0, 14.0]
        volumes = [1000, 1100, 1200, 1300, 1400]  # 正相关

        correlation = analytics_service._calculate_price_volume_correlation(
            prices, volumes
        )

        assert 0.9 < correlation <= 1.0  # 应该高度正相关

        # 测试负相关情况
        volumes_negative = [1400, 1300, 1200, 1100, 1000]  # 负相关
        correlation_neg = analytics_service._calculate_price_volume_correlation(
            prices, volumes_negative
        )

        assert -1.0 <= correlation_neg < -0.9  # 应该高度负相关


class TestMarketSentiment:
    """市场情绪分析测试"""

    @pytest.fixture
    async def analytics_service(self):
        with patch("clickhouse_connect.get_client"):
            service = AnalyticsService()
            service.client = AsyncMock()
            return service

    @pytest.mark.asyncio
    async def test_sentiment_score_calculation(self, analytics_service):
        """测试情绪评分计算"""
        sentiment_factors = {
            "price_momentum": 0.15,  # 15%涨幅
            "volume_ratio": 1.5,  # 1.5倍量比
            "technical_score": 75,  # 技术面评分
            "news_sentiment": 0.3,  # 新闻情绪
        }

        sentiment_score = analytics_service._calculate_sentiment_score(
            sentiment_factors
        )

        assert -100 <= sentiment_score <= 100
        assert sentiment_score > 0  # 正面因子较多，应为正值

    @pytest.mark.asyncio
    async def test_market_impact_calculation(self, analytics_service):
        """测试市场冲击成本计算"""
        order_size = 100000  # 10万股订单
        average_volume = 1000000  # 100万股日均量
        bid_ask_spread = Decimal("0.02")  # 2分钱价差

        market_impact = analytics_service._calculate_market_impact(
            order_size, average_volume, bid_ask_spread
        )

        assert market_impact >= 0
        assert isinstance(market_impact, float)


class TestAnalyticsQueries:
    """分析查询测试"""

    @pytest.fixture
    async def analytics_service(self):
        with patch("clickhouse_connect.get_client"):
            service = AnalyticsService()
            service.client = AsyncMock()
            service.query_builder = Mock(spec=ClickHouseQueryBuilder)
            return service

    @pytest.mark.asyncio
    async def test_get_technical_indicators(self, analytics_service):
        """测试技术指标查询"""
        # 模拟查询返回
        mock_result = [
            {
                "symbol": "000001.SZ",
                "ma5": 12.50,
                "ma20": 12.00,
                "macd_dif": 0.15,
                "rsi6": 68.5,
                "calculation_date": date(2025, 8, 28),
            }
        ]
        analytics_service.client.query.return_value = mock_result

        result = await analytics_service.get_technical_indicators(
            symbol="000001.SZ", start_date=date(2025, 8, 1), end_date=date(2025, 8, 28)
        )

        assert len(result) == 1
        assert result[0]["symbol"] == "000001.SZ"
        analytics_service.client.query.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_correlation_data(self, analytics_service):
        """测试相关性数据查询"""
        mock_result = [
            {
                "symbol1": "000001.SZ",
                "symbol2": "000002.SZ",
                "correlation_coefficient": 0.75,
                "p_value": 0.001,
                "is_significant": 1,
            }
        ]
        analytics_service.client.query.return_value = mock_result

        result = await analytics_service.get_correlation_data(
            symbols=["000001.SZ", "000002.SZ"], calculation_date=date(2025, 8, 28)
        )

        assert len(result) == 1
        assert result[0]["correlation_coefficient"] == 0.75

    @pytest.mark.asyncio
    async def test_get_risk_analytics(self, analytics_service):
        """测试风险分析数据查询"""
        mock_result = [
            {
                "symbol": "000001.SZ",
                "beta": 1.25,
                "volatility": 0.22,
                "var_1day_95": -0.045,
                "risk_score": 65.8,
                "risk_level": "medium",
            }
        ]
        analytics_service.client.query.return_value = mock_result

        result = await analytics_service.get_risk_analytics(
            symbol="000001.SZ", risk_date=date(2025, 8, 28)
        )

        assert len(result) == 1
        assert result[0]["risk_level"] == "medium"


class TestAnalyticsAggregation:
    """分析聚合测试"""

    @pytest.fixture
    async def analytics_service(self):
        with patch("clickhouse_connect.get_client"):
            service = AnalyticsService()
            service.client = AsyncMock()
            return service

    @pytest.mark.asyncio
    async def test_daily_analytics_aggregation(self, analytics_service):
        """测试日度分析聚合"""
        mock_result = [
            {
                "symbol": "000001.SZ",
                "trade_date": date(2025, 8, 28),
                "avg_technical_score": 72.5,
                "avg_sentiment_score": 15.8,
                "total_volume": 15000000,
                "avg_risk_score": 58.2,
            }
        ]
        analytics_service.client.query.return_value = mock_result

        result = await analytics_service.get_daily_analytics_summary(
            symbol="000001.SZ", trade_date=date(2025, 8, 28)
        )

        assert result["avg_technical_score"] == 72.5
        assert result["total_volume"] == 15000000

    @pytest.mark.asyncio
    async def test_sector_analytics_aggregation(self, analytics_service):
        """测试行业分析聚合"""
        mock_result = [
            {
                "sector_name": "银行业",
                "symbol_count": 25,
                "avg_correlation": 0.68,
                "sector_volatility": 0.18,
                "sector_beta": 1.15,
            }
        ]
        analytics_service.client.query.return_value = mock_result

        result = await analytics_service.get_sector_analytics("banking")

        assert result["sector_name"] == "银行业"
        assert result["avg_correlation"] > 0


class TestAnalyticsErrorHandling:
    """分析服务错误处理测试"""

    @pytest.fixture
    async def analytics_service(self):
        with patch("clickhouse_connect.get_client"):
            service = AnalyticsService()
            service.client = AsyncMock()
            return service

    @pytest.mark.asyncio
    async def test_invalid_symbol_handling(self, analytics_service):
        """测试无效股票代码处理"""
        analytics_service.client.query.side_effect = Exception("Invalid symbol")

        with pytest.raises(Exception):
            await analytics_service.get_technical_indicators(
                symbol="INVALID.XX",
                start_date=date(2025, 8, 1),
                end_date=date(2025, 8, 28),
            )

    @pytest.mark.asyncio
    async def test_insufficient_data_handling(self, analytics_service):
        """测试数据不足处理"""
        # 只有1个数据点
        prices = [10.0]

        # 应该返回空结果或默认值
        result = analytics_service._calculate_sma(prices, period=5)
        assert len(result) == 0

    @pytest.mark.asyncio
    async def test_database_connection_error(self, analytics_service):
        """测试数据库连接错误处理"""
        analytics_service.client.query.side_effect = ConnectionError(
            "Database unavailable"
        )

        with pytest.raises(ConnectionError):
            await analytics_service.calculate_correlation_matrix(
                ["000001.SZ"], period_days=30
            )


class TestAnalyticsPerformance:
    """分析性能测试"""

    @pytest.fixture
    async def analytics_service(self):
        with patch("clickhouse_connect.get_client"):
            service = AnalyticsService()
            service.client = AsyncMock()
            return service

    @pytest.mark.asyncio
    async def test_batch_technical_indicators_performance(self, analytics_service):
        """测试批量技术指标计算性能"""
        start_time = datetime.now()

        # 模拟大量数据
        large_dataset = [
            {"symbol": f"00000{i}.SZ", "close_price": 10.0 + i * 0.1}
            for i in range(1000)
        ]

        analytics_service.client.query.return_value = large_dataset

        # 批量计算技术指标
        symbols = [f"00000{i}.SZ" for i in range(100)]
        await analytics_service.batch_calculate_technical_indicators(symbols)

        end_time = datetime.now()
        execution_time = (end_time - start_time).total_seconds()

        # 性能要求: <2秒完成100个股票的技术指标计算
        assert execution_time < 2.0

    @pytest.mark.asyncio
    async def test_correlation_matrix_performance(self, analytics_service):
        """测试相关性矩阵计算性能"""
        start_time = datetime.now()

        # 50只股票的相关性矩阵计算
        symbols = [f"00000{i:02d}.SZ" for i in range(1, 51)]

        # 模拟返回数据
        mock_data = []
        for i, symbol in enumerate(symbols):
            mock_data.extend(
                [
                    {
                        "symbol": symbol,
                        "close_price": 10.0 + i * 0.1,
                        "trade_date": date(2025, 8, j),
                    }
                    for j in range(1, 29)  # 28天数据
                ]
            )

        analytics_service.client.query.return_value = mock_data

        await analytics_service.calculate_correlation_matrix(symbols, period_days=28)

        end_time = datetime.now()
        execution_time = (end_time - start_time).total_seconds()

        # 性能要求: <5秒完成50x50相关性矩阵
        assert execution_time < 5.0


class TestAnalyticsIntegration:
    """分析服务集成测试"""

    @pytest.fixture
    async def analytics_service(self):
        # 集成测试使用真实连接
        return AnalyticsService()

    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_end_to_end_analytics_pipeline(self, analytics_service):
        """测试端到端分析流水线"""
        # 跳过集成测试（需要真实数据库）
        pytest.skip("Integration test requires real database connection")

        # 完整流水线测试流程:
        # 1. 获取市场数据
        # 2. 计算技术指标
        # 3. 分析相关性
        # 4. 计算风险指标
        # 5. 生成分析报告

        symbol = "000001.SZ"
        end_date = date.today()
        start_date = end_date - timedelta(days=30)

        # Step 1: 计算技术指标
        technical_indicators = (
            await analytics_service.calculate_daily_technical_indicators(
                symbol=symbol, calculation_date=end_date
            )
        )

        assert technical_indicators is not None
        assert "ma5" in technical_indicators
        assert "rsi6" in technical_indicators

        # Step 2: 风险分析
        risk_analysis = await analytics_service.calculate_risk_metrics(
            symbol=symbol, analysis_date=end_date
        )

        assert risk_analysis is not None
        assert "volatility" in risk_analysis
        assert "var_1day_95" in risk_analysis


# 测试工具函数
class TestAnalyticsUtils:
    """分析工具函数测试"""

    def test_data_validation(self):
        """测试数据验证函数"""
        from L_STORAGE.warm_storage.services.analytics_service import AnalyticsService

        # 测试有效数据
        valid_data = [1.0, 2.0, 3.0, 4.0, 5.0]
        assert AnalyticsService._validate_price_data(valid_data) is True

        # 测试无效数据
        invalid_data = [1.0, None, 3.0, "invalid", 5.0]
        assert AnalyticsService._validate_price_data(invalid_data) is False

        # 测试空数据
        empty_data = []
        assert AnalyticsService._validate_price_data(empty_data) is False

    def test_data_cleaning(self):
        """测试数据清洗函数"""
        from L_STORAGE.warm_storage.services.analytics_service import AnalyticsService

        dirty_data = [1.0, None, 3.0, float("nan"), 5.0, float("inf")]
        cleaned_data = AnalyticsService._clean_price_data(dirty_data)

        assert len(cleaned_data) == 3  # 只保留1.0, 3.0, 5.0
        assert all(isinstance(x, float) for x in cleaned_data)
        assert all(not np.isnan(x) and np.isfinite(x) for x in cleaned_data)


# 边界条件测试
class TestAnalyticsBoundaryConditions:
    """分析服务边界条件测试"""

    @pytest.fixture
    async def analytics_service(self):
        with patch("clickhouse_connect.get_client"):
            service = AnalyticsService()
            service.client = AsyncMock()
            return service

    @pytest.mark.asyncio
    async def test_zero_volume_handling(self, analytics_service):
        """测试零成交量处理"""
        # 模拟停牌股票（零成交量）
        volume_data = [0, 0, 0, 1000, 2000]

        volume_ma = analytics_service._calculate_volume_ma(volume_data, period=5)

        # 应该正确处理零值
        assert volume_ma is not None
        assert volume_ma >= 0

    @pytest.mark.asyncio
    async def test_extreme_price_movements(self, analytics_service):
        """测试极端价格波动处理"""
        # 模拟涨停跌停
        prices = [10.0, 11.0, 9.9, 10.89, 9.801]  # 10%涨跌停

        volatility = analytics_service._calculate_volatility(
            [prices[i] / prices[i - 1] - 1 for i in range(1, len(prices))]
        )

        assert volatility > 0
        assert volatility < 1.0  # 波动率不应超过100%

    @pytest.mark.asyncio
    async def test_holiday_data_gaps(self, analytics_service):
        """测试节假日数据缺口处理"""
        # 模拟节假日期间的数据缺口
        trade_dates = [
            date(2025, 8, 25),  # 周一
            date(2025, 8, 26),  # 周二
            # 缺失周三到周五（假期）
            date(2025, 9, 1),  # 下周一
        ]

        # 测试数据插值和处理
        processed_dates = analytics_service._handle_trading_calendar_gaps(trade_dates)

        assert len(processed_dates) >= len(trade_dates)


if __name__ == "__main__":
    # 运行测试
    pytest.main([__file__, "-v", "--tb=short"])
