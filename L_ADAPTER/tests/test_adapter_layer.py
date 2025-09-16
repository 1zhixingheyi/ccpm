"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: 适配器层主要测试文件
Dependencies: pytest、asyncio、pydantic
Status: Development

Description:
    L_ADAPTER适配器层的主要测试文件，
    涵盖所有适配器的基础功能和集成测试。

Change History:
- v1.0 (2025-08-28): 初始版本，实现适配器层核心测试
"""

import pytest
import asyncio
from datetime import datetime, date
from decimal import Decimal
from typing import Dict, Any, List

from L_ADAPTER.tests.base.models.data_schemas import StandardKlineData, StandardSignal
from L_ADAPTER.tests.base.models.adapter_models import HealthStatus
from L_ADAPTER.tests import adapter_manager


class TestAdapterLayer:
    """适配器层测试类"""
    
    @pytest.fixture(autouse=True)
    async def setup_teardown(self):
        """测试前后的设置和清理"""
        # 设置
        await adapter_manager.initialize()
        yield
        # 清理
        await adapter_manager.shutdown()
    
    @pytest.mark.asyncio
    async def test_adapter_manager_initialization(self):
        """测试适配器管理器初始化"""
        assert adapter_manager._initialized
        
        # 检查可用适配器
        available_adapters = await adapter_manager.get_available_adapters()
        assert len(available_adapters) > 0
    
    @pytest.mark.asyncio
    async def test_data_adapters_health(self):
        """测试数据源适配器健康检查"""
        from L_ADAPTER.tests.data_adapters.akshare_adapter import AKShareClient
        from L_ADAPTER.tests.data_adapters.tushare_adapter import TushareClient
        from L_ADAPTER.tests.data_adapters.qmt_adapter import QMTDataClient
        
        adapters = [AKShareClient(), TushareClient(), QMTDataClient()]
        
        for adapter in adapters:
            health_response = await adapter.health_check()
            assert health_response.adapter_name is not None
            assert health_response.status in [HealthStatus.HEALTHY, HealthStatus.UNHEALTHY]
    
    @pytest.mark.asyncio
    async def test_strategy_adapters_health(self):
        """测试策略引擎适配器健康检查"""
        from L_ADAPTER.tests.strategy_adapters.czsc_adapter import CZSCStrategyEngine
        from L_ADAPTER.tests.strategy_adapters.finrl_adapter import FinRLStrategyEngine
        from L_ADAPTER.tests.strategy_adapters.vnpy_adapter import VeighNaStrategyEngine
        
        adapters = [CZSCStrategyEngine(), FinRLStrategyEngine(), VeighNaStrategyEngine()]
        
        for adapter in adapters:
            health_response = await adapter.health_check()
            assert health_response.adapter_name is not None
            assert health_response.status in [HealthStatus.HEALTHY, HealthStatus.UNHEALTHY]
    
    @pytest.mark.asyncio
    async def test_backtest_adapters_health(self):
        """测试回测引擎适配器健康检查"""
        from L_ADAPTER.tests.backtest_adapters.backtrader_adapter.services.backtrader_engine import BacktraderEngine
        from L_ADAPTER.tests.backtest_adapters.quantaxis_adapter.services.quantaxis_engine import QuantAxisEngine
        
        adapters = [BacktraderEngine(), QuantAxisEngine()]
        
        for adapter in adapters:
            health_response = await adapter.health_check()
            assert health_response.adapter_name is not None
            assert health_response.status in [HealthStatus.HEALTHY, HealthStatus.UNHEALTHY]
    
    @pytest.mark.asyncio
    async def test_trading_adapters_health(self):
        """测试交易接口适配器健康检查"""
        from L_ADAPTER.tests.trading_adapters.zvt_adapter.services.zvt_client import ZVTTradingClient
        from L_ADAPTER.tests.trading_adapters.qteasy_adapter.services.qteasy_client import QTeasyTradingClient
        from L_ADAPTER.tests.trading_adapters.easytrader_adapter.services.easytrader_client import EasyTraderClient
        
        adapters = [ZVTTradingClient(), QTeasyTradingClient(), EasyTraderClient()]
        
        for adapter in adapters:
            health_response = await adapter.health_check()
            assert health_response.adapter_name is not None
            assert health_response.status in [HealthStatus.HEALTHY, HealthStatus.UNHEALTHY]
    
    @pytest.mark.asyncio
    async def test_data_conversion(self):
        """测试数据转换功能"""
        # 创建测试数据
        test_kline = StandardKlineData(
            symbol="000001.SZ",
            timestamp=datetime.now(),
            open_price=Decimal("10.00"),
            high_price=Decimal("10.50"),
            low_price=Decimal("9.80"),
            close_price=Decimal("10.20"),
            volume=1000000,
            amount=Decimal("10200000")
        )
        
        # 测试数据转换工具
        from L_ADAPTER.tests.base.utils.data_converter import DataConverter
        converter = DataConverter()
        
        # 转换为不同格式
        akshare_format = converter.to_akshare_format([test_kline])
        tushare_format = converter.to_tushare_format([test_kline])
        
        assert len(akshare_format) == 1
        assert len(tushare_format) == 1
    
    def test_model_validation(self):
        """测试数据模型验证"""
        # 测试标准K线数据模型
        valid_kline = StandardKlineData(
            symbol="000001.SZ",
            timestamp=datetime.now(),
            open_price=Decimal("10.00"),
            high_price=Decimal("10.50"),
            low_price=Decimal("9.80"),
            close_price=Decimal("10.20"),
            volume=1000000
        )
        
        assert valid_kline.symbol == "000001.SZ"
        assert valid_kline.open_price == Decimal("10.00")
        
        # 测试无效数据
        with pytest.raises(ValueError):
            StandardKlineData(
                symbol="",  # 无效的空符号
                timestamp=datetime.now(),
                open_price=Decimal("10.00"),
                high_price=Decimal("10.50"),
                low_price=Decimal("9.80"),
                close_price=Decimal("10.20"),
                volume=1000000
            )


class TestDataAdapters:
    """数据源适配器专项测试"""
    
    @pytest.mark.asyncio
    async def test_akshare_adapter(self):
        """测试AKShare适配器"""
        from L_ADAPTER.tests.data_adapters.akshare_adapter import AKShareClient
        
        client = AKShareClient()
        
        # 测试初始化
        await client.initialize()
        
        # 测试获取适配器信息
        info = await client.get_adapter_info()
        assert info.name == "AKShare数据客户端"
        
        # 清理
        await client.shutdown()
    
    @pytest.mark.asyncio
    async def test_tushare_adapter(self):
        """测试Tushare适配器"""
        from L_ADAPTER.tests.data_adapters.tushare_adapter import TushareClient
        
        client = TushareClient()
        
        # 测试初始化
        await client.initialize()
        
        # 测试获取适配器信息
        info = await client.get_adapter_info()
        assert info.name == "Tushare数据客户端"
        
        # 清理
        await client.shutdown()


class TestStrategyAdapters:
    """策略引擎适配器专项测试"""
    
    @pytest.mark.asyncio
    async def test_czsc_adapter(self):
        """测试CZSC适配器"""
        from L_ADAPTER.tests.strategy_adapters.czsc_adapter import CZSCStrategyEngine
        from L_ADAPTER.tests.base.interfaces.strategy_interface import StrategyConfig
        
        engine = CZSCStrategyEngine()
        
        # 测试初始化
        await engine.initialize()
        
        # 测试策略配置
        config = StrategyConfig(
            strategy_name="测试CZSC策略",
            strategy_version="v1.0",
            strategy_type="trend",
            parameters={
                "period": "1d",
                "analysis_type": "trend"
            }
        )
        
        # 测试配置验证
        is_valid = await engine.validate_strategy_config(config)
        assert is_valid
        
        # 清理
        await engine.shutdown()


class TestBacktestAdapters:
    """回测引擎适配器专项测试"""
    
    @pytest.mark.asyncio
    async def test_backtrader_adapter(self):
        """测试Backtrader适配器"""
        from L_ADAPTER.tests.backtest_adapters.backtrader_adapter.services.backtrader_engine import BacktraderEngine
        from L_ADAPTER.tests.base.interfaces.backtest_interface import BacktestConfig
        
        engine = BacktraderEngine()
        
        # 测试初始化
        await engine.initialize()
        
        # 测试回测配置
        config = BacktestConfig(
            backtest_name="测试回测",
            backtest_version="v1.0",
            strategy_code="# 测试策略代码",
            start_date=date(2024, 1, 1),
            end_date=date(2024, 12, 31),
            initial_capital=Decimal("100000")
        )
        
        # 测试创建回测
        backtest_id = await engine.create_backtest(config)
        assert backtest_id.startswith("bt_")
        
        # 测试获取回测列表
        backtest_list = await engine.get_backtest_list()
        assert len(backtest_list) >= 1
        
        # 清理
        await engine.delete_backtest(backtest_id)
        await engine.shutdown()


class TestTradingAdapters:
    """交易接口适配器专项测试"""
    
    @pytest.mark.asyncio
    async def test_trading_adapters_basic(self):
        """测试交易适配器基础功能"""
        from L_ADAPTER.tests.trading_adapters.zvt_adapter.services.zvt_client import ZVTTradingClient
        from L_ADAPTER.tests.trading_adapters.qteasy_adapter.services.qteasy_client import QTeasyTradingClient
        from L_ADAPTER.tests.base.interfaces.trading_interface import TradingConfig
        
        # 测试配置
        config = TradingConfig(
            account_id="test_account",
            broker_type="simulation"
        )
        
        adapters = [ZVTTradingClient(), QTeasyTradingClient()]
        
        for adapter in adapters:
            # 测试适配器信息
            info = await adapter.get_adapter_info()
            assert info.name is not None
            
            # 测试支持的标的
            symbols = await adapter.get_supported_symbols()
            assert len(symbols) > 0


# 运行测试的便捷函数
async def run_all_tests():
    """运行所有适配器层测试"""
    print("开始运行适配器层测试...")
    
    # 使用pytest运行测试
    import subprocess
    result = subprocess.run([
        'pytest', 
        'E:/AI/code_2/lianghua/lianghuakaifa_v2/L_ADAPTER/tests/',
        '-v',
        '--tb=short'
    ], capture_output=True, text=True)
    
    print(f"测试结果: {'通过' if result.returncode == 0 else '失败'}")
    print(result.stdout)
    if result.stderr:
        print("错误信息:", result.stderr)
    
    return result.returncode == 0


if __name__ == "__main__":
    # 直接运行测试
    asyncio.run(run_all_tests())