"""
基础导入测试

验证Service Layer各模块能够正确导入和基本功能：
1. 模型类导入测试
2. 服务类导入测试
3. 基础组件导入测试
4. 配置和初始化测试

Author: Claude-06 (Service Layer Developer)
Created: 2025-08-28
Version: v1.0
"""

import pytest
import sys
from pathlib import Path

# 添加Service Layer到Python路径
service_layer_root = Path(__file__).parent.parent
sys.path.insert(0, str(service_layer_root))


@pytest.mark.unit
class TestBasicImports:
    """基础导入测试"""
    
    def test_import_service_models(self):
        """测试服务模型导入"""
        try:
            from base.models.service_models import (
                ServiceConfig,
                ServiceRequest, 
                ServiceResponse,
                ErrorResponse,
                BatchRequest,
                BatchResponse
            )
            assert True
        except ImportError as e:
            pytest.fail(f"服务模型导入失败: {e}")
    
    
    def test_import_base_interfaces(self):
        """测试基础接口导入"""
        try:
            from base.interfaces.service_interface import (
                IQuantService,
                IMarketDataService,
                ITradingService,
                IRiskService,
                IPortfolioService
            )
            assert True
        except ImportError as e:
            pytest.fail(f"基础接口导入失败: {e}")
    
    
    def test_import_market_data_models(self):
        """测试市场数据模型导入"""
        try:
            from market_data_service.models.market_data_models import (
                MarketData,
                DataQualityResult,
                DataSubscription
            )
            assert True
        except ImportError as e:
            pytest.fail(f"市场数据模型导入失败: {e}")
    
    
    def test_import_trading_models(self):
        """测试交易模型导入"""
        try:
            from trading_service.models.trading_models import (
                Order,
                OrderStatus,
                TradingSide,
                Position,
                Trade
            )
            assert True
        except ImportError as e:
            pytest.fail(f"交易模型导入失败: {e}")
    
    
    def test_import_risk_models(self):
        """测试风险模型导入"""
        try:
            from risk_service.models.risk_models import (
                RiskMetrics,
                VaRResult,
                RiskLimit,
                StressTestResult
            )
            assert True
        except ImportError as e:
            pytest.fail(f"风险模型导入失败: {e}")
    
    
    def test_import_portfolio_models(self):
        """测试组合模型导入"""
        try:
            from portfolio_service.models.portfolio_models import (
                Portfolio,
                Position,
                AssetAllocation,
                PortfolioPerformance
            )
            assert True
        except ImportError as e:
            pytest.fail(f"组合模型导入失败: {e}")


@pytest.mark.unit
class TestBasicModelCreation:
    """基础模型创建测试"""
    
    def test_create_service_config(self):
        """测试创建服务配置"""
        from base.models.service_models import ServiceConfig, ServiceType
        from decimal import Decimal
        
        config = ServiceConfig(
            service_name="test_service",
            service_type=ServiceType.MARKET_DATA,
            host="localhost",
            port=8000
        )
        
        assert config.service_name == "test_service"
        assert config.service_type == ServiceType.MARKET_DATA
        assert config.host == "localhost"
        assert config.port == 8000
    
    
    def test_create_market_data(self):
        """测试创建市场数据"""
        from market_data_service.models.market_data_models import MarketData
        from datetime import datetime
        from decimal import Decimal
        
        market_data = MarketData(
            symbol="000001.SZ",
            timestamp=datetime.now(),
            open=Decimal("10.00"),
            high=Decimal("10.50"),
            low=Decimal("9.80"),
            close=Decimal("10.20"),
            volume=1000000
        )
        
        assert market_data.symbol == "000001.SZ"
        assert market_data.open == Decimal("10.00")
        assert market_data.volume == 1000000
    
    
    def test_create_order(self):
        """测试创建订单"""
        from trading_service.models.trading_models import Order, OrderType, TradingSide
        from decimal import Decimal
        from datetime import datetime
        
        order = Order(
            portfolio_id="test_portfolio",
            symbol="000001.SZ",
            order_type=OrderType.LIMIT,
            side=TradingSide.BUY,
            quantity=1000,
            price=Decimal("10.20"),
            timestamp=datetime.now()
        )
        
        assert order.symbol == "000001.SZ"
        assert order.side == TradingSide.BUY
        assert order.quantity == 1000
        assert order.price == Decimal("10.20")
    
    
    def test_create_portfolio(self):
        """测试创建组合"""
        from portfolio_service.models.portfolio_models import Portfolio, PortfolioType
        from decimal import Decimal
        
        portfolio = Portfolio(
            name="测试组合",
            portfolio_type=PortfolioType.EQUITY,
            initial_capital=Decimal("1000000.00")
        )
        
        assert portfolio.name == "测试组合"
        assert portfolio.portfolio_type == PortfolioType.EQUITY
        assert portfolio.initial_capital == Decimal("1000000.00")


@pytest.mark.integration
class TestBasicServiceCreation:
    """基础服务创建测试"""
    
    @pytest.fixture
    def test_config(self):
        """测试配置"""
        return {
            'service_name': 'test_service',
            'host': 'localhost',
            'port': 8000,
            'timeout_seconds': 30
        }
    
    
    def test_create_market_data_service(self, test_config):
        """测试创建市场数据服务"""
        try:
            from market_data_service.services.market_data_service import MarketDataService
            
            service = MarketDataService(config=test_config)
            assert service is not None
            assert service._config == test_config
            
        except Exception as e:
            pytest.fail(f"市场数据服务创建失败: {e}")
    
    
    def test_create_trading_service(self, test_config):
        """测试创建交易服务"""
        try:
            from trading_service.services.trading_service import TradingService
            
            service = TradingService(config=test_config)
            assert service is not None
            assert service._config == test_config
            
        except Exception as e:
            pytest.fail(f"交易服务创建失败: {e}")
    
    
    def test_create_risk_service(self, test_config):
        """测试创建风险服务"""
        try:
            from risk_service.services.risk_service import RiskService
            
            service = RiskService(config=test_config)
            assert service is not None
            assert service._config == test_config
            
        except Exception as e:
            pytest.fail(f"风险服务创建失败: {e}")


if __name__ == "__main__":
    # 直接运行基础测试
    import subprocess
    
    print("🧪 运行基础导入和创建测试...")
    
    result = subprocess.run([
        'pytest', 
        __file__,
        '-v',
        '--tb=short'
    ], capture_output=True, text=True)
    
    print("标准输出:")
    print(result.stdout)
    
    if result.stderr:
        print("错误输出:")
        print(result.stderr)
    
    print(f"测试结果: {'✅ 通过' if result.returncode == 0 else '❌ 失败'}")
    
    sys.exit(result.returncode)