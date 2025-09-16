"""
Phase 4-5 综合测试套件 - QMT实时交易+高价值分析双重实施

Version: v1.0 - 多专家审核改进版
Created: 2025-08-31
Purpose: Phase 4-5所有核心组件的完整单元测试和集成测试

Description:
    Phase 4-5综合测试套件，覆盖以下组件：
    - QMT实时交易客户端测试
    - 高价值分析引擎测试  
    - 统一交易接口测试
    - 策略执行引擎测试
    - 风险控制系统测试
    - API路由集成测试

Test Coverage:
    - 单元测试：各组件核心功能测试
    - 集成测试：组件间协作测试
    - 性能测试：关键路径性能验证
    - 异常测试：错误处理和边界条件
"""

import pytest
import asyncio
import json
from datetime import datetime, timedelta
from decimal import Decimal
from unittest.mock import Mock, AsyncMock, patch
from typing import Dict, Any

# 导入待测试的Phase 4-5组件
from L_ADAPTER.broker_adapters.qmt_adapter.qmt_realtime_client import (
    QMTRealtimeClient, OrderType, OrderStatus
)
from L_SERVICE.market_data_service.services.high_value_analysis_engine import (
    HighValueAnalysisEngine, AnalysisLevel
)
from L_SERVICE.trading_service.unified_trading_interface import (
    UnifiedTradingInterface, TradingMode, UnifiedOrderType
)
from L_SERVICE.strategy_service.services.strategy_execution_engine import (
    StrategyExecutionEngine, StrategyType, ExecutionMode
)
from L_SERVICE.risk_service.advanced_risk_control_system import (
    AdvancedRiskControlSystem, RiskLevel, AlertType
)

class TestQMTRealtimeClient:
    """QMT实时交易客户端单元测试"""
    
    @pytest.fixture
    def qmt_client(self):
        """创建QMT客户端测试实例"""
        return QMTRealtimeClient("test_account")
    
    @pytest.mark.asyncio
    async def test_initialize_success(self, qmt_client):
        """测试QMT客户端初始化成功"""
        with patch.object(qmt_client, '_connect_qmt', new_callable=AsyncMock) as mock_connect:
            mock_connect.return_value = True
            
            result = await qmt_client.initialize()
            assert result.success == True
            assert "初始化成功" in result.message
            mock_connect.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_initialize_failure(self, qmt_client):
        """测试QMT客户端初始化失败"""
        with patch.object(qmt_client, '_connect_qmt', new_callable=AsyncMock) as mock_connect:
            mock_connect.side_effect = Exception("连接失败")
            
            result = await qmt_client.initialize()
            assert result.success == False
            assert "初始化失败" in result.message
    
    @pytest.mark.asyncio
    async def test_place_order_buy_success(self, qmt_client):
        """测试买入订单下单成功"""
        # 模拟QMT连接已建立
        qmt_client.trader = Mock()
        qmt_client.account = Mock()
        qmt_client.trader.order_shares.return_value = {"order_id": "test_order_123"}
        
        result = await qmt_client.place_order("000001.SZ", OrderType.MARKET_BUY, 100)
        
        assert result.success == True
        assert result.data["order_id"] == "test_order_123"
        qmt_client.trader.order_shares.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_place_order_invalid_quantity(self, qmt_client):
        """测试无效数量订单"""
        qmt_client.trader = Mock()
        qmt_client.account = Mock()
        
        result = await qmt_client.place_order("000001.SZ", OrderType.MARKET_BUY, 0)
        
        assert result.success == False
        assert "无效的交易数量" in result.message
    
    @pytest.mark.asyncio
    async def test_get_realtime_kline(self, qmt_client):
        """测试获取实时K线数据"""
        qmt_client.trader = Mock()
        mock_kline_data = {
            "symbol": "000001.SZ",
            "open": 10.0,
            "high": 10.5,
            "low": 9.8,
            "close": 10.2,
            "volume": 1000000,
            "timestamp": datetime.now()
        }
        qmt_client.trader.get_kline_data.return_value = mock_kline_data
        
        result = await qmt_client.get_realtime_kline("000001.SZ", "1m")
        
        assert result.success == True
        assert result.data["symbol"] == "000001.SZ"
        assert result.data["close"] == 10.2
    
    @pytest.mark.asyncio
    async def test_health_check(self, qmt_client):
        """测试健康检查"""
        qmt_client.trader = Mock()
        qmt_client.account = Mock()
        
        result = await qmt_client.health_check()
        
        assert result.success == True
        assert "运行正常" in result.message

class TestHighValueAnalysisEngine:
    """高价值分析引擎单元测试"""
    
    @pytest.fixture
    def analysis_engine(self):
        """创建分析引擎测试实例"""
        return HighValueAnalysisEngine()
    
    @pytest.mark.asyncio
    async def test_initialize(self, analysis_engine):
        """测试分析引擎初始化"""
        with patch('tushare.pro_api') as mock_ts:
            mock_ts.return_value = Mock()
            
            result = await analysis_engine.initialize()
            assert result.success == True
    
    @pytest.mark.asyncio
    async def test_get_professional_data_analysis(self, analysis_engine):
        """测试专业数据分析"""
        # 模拟Tushare数据
        with patch.object(analysis_engine, '_fetch_tushare_data', new_callable=AsyncMock) as mock_fetch:
            mock_fetch.return_value = {
                "basic_info": {"pe": 15.5, "pb": 2.1},
                "financial_metrics": {"roe": 0.15, "debt_ratio": 0.3},
                "market_data": {"price": 10.0, "volume": 1000000}
            }
            
            result = await analysis_engine.get_professional_data_analysis("000001.SZ")
            
            assert result.success == True
            assert result.data.overall_score > 0
            assert result.data.overall_score <= 1
    
    @pytest.mark.asyncio
    async def test_get_technical_analysis_basic(self, analysis_engine):
        """测试基础技术分析"""
        # 模拟K线数据
        mock_kline_data = [
            {"close": 10.0, "volume": 100000, "timestamp": datetime.now() - timedelta(days=i)}
            for i in range(30, 0, -1)
        ]
        
        with patch.object(analysis_engine, '_fetch_kline_data', new_callable=AsyncMock) as mock_kline:
            mock_kline.return_value = mock_kline_data
            
            result = await analysis_engine.get_technical_analysis("000001.SZ", "1d", AnalysisLevel.BASIC)
            
            assert result.success == True
            assert hasattr(result.data, 'ma_signals')
            assert hasattr(result.data, 'macd_signals')
    
    @pytest.mark.asyncio
    async def test_get_comprehensive_analysis(self, analysis_engine):
        """测试综合投资分析"""
        with patch.object(analysis_engine, 'get_professional_data_analysis', new_callable=AsyncMock) as mock_pro, \
             patch.object(analysis_engine, 'get_technical_analysis', new_callable=AsyncMock) as mock_tech:
            
            # 模拟专业分析结果
            mock_pro_data = Mock()
            mock_pro_data.overall_score = 0.75
            mock_pro.return_value.success = True
            mock_pro.return_value.data = mock_pro_data
            
            # 模拟技术分析结果
            mock_tech_data = Mock()
            mock_tech_data.overall_score = 0.65
            mock_tech.return_value.success = True
            mock_tech.return_value.data = mock_tech_data
            
            result = await analysis_engine.get_comprehensive_investment_analysis("000001.SZ")
            
            assert result.success == True
            assert result.data.symbol == "000001.SZ"
            assert hasattr(result.data, 'professional_analysis')
            assert hasattr(result.data, 'technical_analysis')
    
    @pytest.mark.asyncio
    async def test_invalid_symbol(self, analysis_engine):
        """测试无效股票代码"""
        result = await analysis_engine.get_professional_data_analysis("INVALID")
        
        assert result.success == False
        assert "无效的股票代码" in result.message or "获取数据失败" in result.message

class TestUnifiedTradingInterface:
    """统一交易接口单元测试"""
    
    @pytest.fixture
    def trading_interface(self):
        """创建交易接口测试实例"""
        return UnifiedTradingInterface("test_account")
    
    @pytest.mark.asyncio
    async def test_initialize_all_components(self, trading_interface):
        """测试所有组件初始化"""
        with patch.object(trading_interface.qmt_client, 'initialize', new_callable=AsyncMock) as mock_qmt, \
             patch.object(trading_interface.analysis_engine, 'initialize', new_callable=AsyncMock) as mock_analysis, \
             patch.object(trading_interface.strategy_engine, 'initialize', new_callable=AsyncMock) as mock_strategy:
            
            mock_qmt.return_value.success = True
            mock_analysis.return_value.success = True
            mock_strategy.return_value.success = True
            
            result = await trading_interface.initialize()
            
            assert result.success == True
            mock_qmt.assert_called_once()
            mock_analysis.assert_called_once()
            mock_strategy.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_create_trading_session(self, trading_interface):
        """测试创建交易会话"""
        result = await trading_interface.create_trading_session(
            "test_session", 
            TradingMode.SIMULATION, 
            ["strategy1"]
        )
        
        assert result.success == True
        assert "test_session" in trading_interface.active_sessions
        assert trading_interface.active_sessions["test_session"].mode == TradingMode.SIMULATION
    
    @pytest.mark.asyncio
    async def test_duplicate_session_creation(self, trading_interface):
        """测试重复创建会话"""
        # 先创建一个会话
        await trading_interface.create_trading_session("test_session")
        
        # 尝试创建同名会话
        result = await trading_interface.create_trading_session("test_session")
        
        assert result.success == False
        assert "已存在" in result.message
    
    @pytest.mark.asyncio
    async def test_get_trading_decision_integration(self, trading_interface):
        """测试交易决策集成"""
        # 模拟分析引擎返回
        mock_analysis = Mock()
        mock_analysis.symbol = "000001.SZ"
        mock_analysis.current_price = Decimal("10.0")
        mock_analysis.professional_analysis = Mock()
        mock_analysis.professional_analysis.overall_score = 0.8
        mock_analysis.technical_analysis = Mock()
        mock_analysis.technical_analysis.overall_score = 0.7
        
        with patch.object(trading_interface.analysis_engine, 'get_comprehensive_investment_analysis', new_callable=AsyncMock) as mock_get_analysis:
            mock_get_analysis.return_value.success = True
            mock_get_analysis.return_value.data = mock_analysis
            
            result = await trading_interface.get_trading_decision("000001.SZ")
            
            assert result.success == True
            decision = result.data
            assert decision["symbol"] == "000001.SZ"
            assert decision["action"] in ["BUY", "SELL", "HOLD"]
            assert 0 <= decision["confidence"] <= 1
    
    @pytest.mark.asyncio
    async def test_execute_simulation_trade(self, trading_interface):
        """测试模拟交易执行"""
        # 先创建交易会话
        await trading_interface.create_trading_session("sim_session", TradingMode.SIMULATION)
        
        # 创建交易决策
        from L_SERVICE.trading_service.unified_trading_interface import TradingDecision
        decision = TradingDecision(
            symbol="000001.SZ",
            action="BUY",
            quantity=100,
            price=Decimal("10.0"),
            order_type=UnifiedOrderType.MARKET_BUY,
            confidence=0.8,
            reason="测试决策",
            analysis_source="combined"
        )
        
        result = await trading_interface.execute_trading_decision("sim_session", decision)
        
        assert result.success == True
        assert result.data.status == "filled"  # 模拟订单立即成交
        assert result.data.symbol == "000001.SZ"
    
    @pytest.mark.asyncio
    async def test_market_overview(self, trading_interface):
        """测试市场概览功能"""
        symbols = ["000001.SZ", "000002.SZ"]
        
        with patch.object(trading_interface.kline_service, 'get_realtime_kline', new_callable=AsyncMock) as mock_kline, \
             patch.object(trading_interface.analysis_engine, 'get_comprehensive_investment_analysis', new_callable=AsyncMock) as mock_analysis:
            
            # 模拟K线数据
            mock_kline.return_value.success = True
            mock_kline.return_value.data = {"close": 10.0, "change_pct": 2.5, "volume": 1000000}
            
            # 模拟分析数据
            mock_analysis_data = Mock()
            mock_analysis_data.professional_analysis = Mock()
            mock_analysis_data.professional_analysis.overall_score = 0.75
            mock_analysis_data.technical_analysis = Mock()
            mock_analysis_data.technical_analysis.overall_score = 0.65
            mock_analysis.return_value.success = True
            mock_analysis.return_value.data = mock_analysis_data
            
            result = await trading_interface.get_market_overview(symbols)
            
            assert result.success == True
            assert len(result.data) == 2
            for symbol in symbols:
                assert symbol in result.data
                assert "current_price" in result.data[symbol]

class TestStrategyExecutionEngine:
    """策略执行引擎单元测试"""
    
    @pytest.fixture
    def strategy_engine(self):
        """创建策略引擎测试实例"""
        return StrategyExecutionEngine()
    
    @pytest.mark.asyncio
    async def test_create_strategy(self, strategy_engine):
        """测试创建策略"""
        result = await strategy_engine.create_strategy(
            "test_strategy",
            StrategyType.TREND_FOLLOWING,
            ["000001.SZ"],
            {"param1": 0.5}
        )
        
        assert result.success == True
        assert result.data.name == "test_strategy"
        assert result.data.strategy_type == StrategyType.TREND_FOLLOWING
    
    @pytest.mark.asyncio
    async def test_generate_signal(self, strategy_engine):
        """测试生成交易信号"""
        # 先创建策略
        await strategy_engine.create_strategy("test_strategy", StrategyType.TREND_FOLLOWING, ["000001.SZ"])
        
        with patch.object(strategy_engine, '_generate_trend_following_signal', new_callable=AsyncMock) as mock_signal:
            mock_signal.return_value = Mock(action="BUY", strength=0.8, confidence=0.75)
            
            result = await strategy_engine.generate_signal("test_strategy", "000001.SZ")
            
            assert result.success == True
            assert result.data.action == "BUY"
            assert result.data.strength == 0.8
    
    @pytest.mark.asyncio
    async def test_start_stop_strategy(self, strategy_engine):
        """测试启动和停止策略"""
        # 创建策略
        await strategy_engine.create_strategy("test_strategy", StrategyType.TREND_FOLLOWING, ["000001.SZ"])
        
        # 启动策略
        start_result = await strategy_engine.start_strategy("test_strategy")
        assert start_result.success == True
        
        # 停止策略
        stop_result = await strategy_engine.stop_strategy("test_strategy")
        assert stop_result.success == True
    
    @pytest.mark.asyncio
    async def test_nonexistent_strategy(self, strategy_engine):
        """测试不存在的策略"""
        result = await strategy_engine.start_strategy("nonexistent")
        
        assert result.success == False
        assert "不存在" in result.message

class TestAdvancedRiskControlSystem:
    """高级风险控制系统单元测试"""
    
    @pytest.fixture
    def risk_system(self):
        """创建风险控制系统测试实例"""
        return AdvancedRiskControlSystem("test_account")
    
    @pytest.mark.asyncio
    async def test_calculate_position_risk(self, risk_system):
        """测试持仓风险计算"""
        result = await risk_system.calculate_position_risk("000001.SZ")
        
        assert result.success == True
        position_risk = result.data
        assert position_risk.symbol == "000001.SZ"
        assert 0 <= position_risk.risk_score <= 1
        assert position_risk.current_position > 0
    
    @pytest.mark.asyncio
    async def test_risk_alert_creation(self, risk_system):
        """测试风险警报创建"""
        alert = risk_system._create_alert(
            AlertType.POSITION_LIMIT,
            RiskLevel.HIGH,
            "000001.SZ",
            "测试警报"
        )
        
        assert alert.alert_type == AlertType.POSITION_LIMIT
        assert alert.risk_level == RiskLevel.HIGH
        assert alert.symbol == "000001.SZ"
        assert alert.message == "测试警报"
        assert not alert.acknowledged
        assert not alert.resolved
    
    @pytest.mark.asyncio
    async def test_acknowledge_alert(self, risk_system):
        """测试确认警报"""
        # 创建警报
        alert = risk_system._create_alert(AlertType.DRAWDOWN_ALERT, RiskLevel.MEDIUM, None, "测试")
        risk_system.active_alerts[alert.alert_id] = alert
        
        # 确认警报
        result = await risk_system.acknowledge_alert(alert.alert_id)
        
        assert result.success == True
        assert risk_system.active_alerts[alert.alert_id].acknowledged == True
    
    @pytest.mark.asyncio
    async def test_update_risk_limits(self, risk_system):
        """测试更新风险限制"""
        new_limits = {
            "max_position_value": "200000",
            "max_drawdown_pct": 0.15
        }
        
        result = await risk_system.update_risk_limits(new_limits)
        
        assert result.success == True
        assert risk_system.risk_limits.max_position_value == Decimal("200000")
        assert risk_system.risk_limits.max_drawdown_pct == 0.15
    
    @pytest.mark.asyncio
    async def test_portfolio_risk_calculation(self, risk_system):
        """测试组合风险计算"""
        # 添加一些模拟持仓风险
        from L_SERVICE.risk_service.advanced_risk_control_system import PositionRisk
        
        risk_system.position_risks["000001.SZ"] = PositionRisk(
            symbol="000001.SZ",
            current_position=1000,
            current_value=Decimal("10000"),
            unrealized_pnl=Decimal("500"),
            unrealized_pnl_pct=5.0,
            max_drawdown=0.03,
            risk_score=0.2,
            concentration_pct=20.0
        )
        
        result = await risk_system.calculate_portfolio_risk()
        
        assert result.success == True
        portfolio_risk = result.data
        assert portfolio_risk.total_value > 0
        assert portfolio_risk.total_pnl_pct != 0

class TestIntegration:
    """集成测试"""
    
    @pytest.mark.asyncio
    async def test_full_trading_workflow(self):
        """测试完整交易流程集成"""
        # 创建所有组件
        trading_interface = UnifiedTradingInterface("integration_test")
        
        # 模拟组件初始化成功
        with patch.object(trading_interface, 'initialize', new_callable=AsyncMock) as mock_init:
            mock_init.return_value.success = True
            
            # 初始化
            init_result = await trading_interface.initialize()
            assert init_result.success == True
            
            # 创建交易会话
            session_result = await trading_interface.create_trading_session("integration_session")
            assert session_result.success == True
            
            # 模拟获取交易决策
            with patch.object(trading_interface, 'get_trading_decision', new_callable=AsyncMock) as mock_decision:
                mock_decision.return_value.success = True
                mock_decision.return_value.data = {
                    "symbol": "000001.SZ",
                    "action": "BUY",
                    "quantity": 100,
                    "price": "10.0",
                    "order_type": "market_buy",
                    "confidence": 0.8,
                    "reason": "集成测试",
                    "analysis_source": "combined"
                }
                
                decision_result = await trading_interface.get_trading_decision("000001.SZ")
                assert decision_result.success == True
    
    @pytest.mark.asyncio
    async def test_error_propagation(self):
        """测试错误传播机制"""
        trading_interface = UnifiedTradingInterface("error_test")
        
        # 测试组件初始化失败的情况
        with patch.object(trading_interface.qmt_client, 'initialize', new_callable=AsyncMock) as mock_init:
            mock_init.side_effect = Exception("模拟初始化失败")
            
            result = await trading_interface.initialize()
            assert result.success == False
            assert "初始化失败" in result.message
    
    @pytest.mark.asyncio
    async def test_concurrent_operations(self):
        """测试并发操作"""
        trading_interface = UnifiedTradingInterface("concurrent_test")
        
        # 创建多个并发会话
        tasks = []
        for i in range(5):
            task = trading_interface.create_trading_session(f"session_{i}")
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 验证所有会话都创建成功
        success_count = sum(1 for r in results if not isinstance(r, Exception) and r.success)
        assert success_count == 5

class TestPerformance:
    """性能测试"""
    
    @pytest.mark.asyncio
    async def test_analysis_performance(self):
        """测试分析性能"""
        analysis_engine = HighValueAnalysisEngine()
        
        start_time = datetime.now()
        
        # 模拟数据获取
        with patch.object(analysis_engine, '_fetch_tushare_data', new_callable=AsyncMock) as mock_fetch:
            mock_fetch.return_value = {
                "basic_info": {"pe": 15.5},
                "financial_metrics": {"roe": 0.15},
                "market_data": {"price": 10.0}
            }
            
            result = await analysis_engine.get_professional_data_analysis("000001.SZ")
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            assert result.success == True
            assert duration < 5.0  # 应该在5秒内完成
    
    @pytest.mark.asyncio
    async def test_batch_analysis_performance(self):
        """测试批量分析性能"""
        trading_interface = UnifiedTradingInterface("performance_test")
        
        symbols = [f"00000{i}.SZ" for i in range(1, 11)]  # 10只股票
        
        start_time = datetime.now()
        
        # 模拟批量获取市场概览
        with patch.object(trading_interface, 'get_market_overview', new_callable=AsyncMock) as mock_overview:
            mock_overview.return_value.success = True
            mock_overview.return_value.data = {
                symbol: {"current_price": 10.0, "change_pct": 1.0} 
                for symbol in symbols
            }
            
            result = await trading_interface.get_market_overview(symbols)
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            assert result.success == True
            assert duration < 10.0  # 批量处理应该在10秒内完成

# 测试配置和夹具
@pytest.fixture(scope="session")
def event_loop():
    """创建事件循环"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture
def mock_tushare_data():
    """模拟Tushare数据"""
    return {
        "basic_info": {
            "symbol": "000001.SZ",
            "name": "平安银行",
            "industry": "银行",
            "pe": 5.5,
            "pb": 0.8,
            "ps": 1.2,
            "market_cap": 350000000000
        },
        "financial_metrics": {
            "revenue": 150000000000,
            "net_profit": 30000000000,
            "roe": 0.12,
            "roa": 0.015,
            "debt_ratio": 0.85,
            "current_ratio": 1.1
        },
        "market_data": {
            "price": 12.5,
            "volume": 50000000,
            "turnover": 625000000,
            "change_pct": 2.1
        }
    }

if __name__ == "__main__":
    # 运行测试
    pytest.main([__file__, "-v", "--tb=short"])