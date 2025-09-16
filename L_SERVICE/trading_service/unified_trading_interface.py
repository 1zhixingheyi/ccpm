"""
统一交易接口 - Phase 4-5 QMT实时交易+高价值分析双重实施

Version: v1.0 - Phase 4-5 双重实施版
Created: 2025-08-31
Purpose: 统一交易接口，集成QMT实时交易、高价值分析和策略执行

Description:
    统一交易接口，整合Phase 4-5所有核心功能：
    - 集成QMT实时交易功能
    - 融合高价值分析引擎  
    - 统一策略执行管理
    - 提供标准化交易API
    - 支持多种交易模式和策略类型

Architecture: 五层架构 - L_SERVICE/trading_service
Dependencies: 
    - QMT实时交易客户端 (L_ADAPTER)
    - 高价值分析引擎 (L_SERVICE)
    - 策略执行引擎 (L_SERVICE)
    - 实时K线服务 (L_SERVICE)
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, Field
from dataclasses import dataclass

# 导入Phase 4-5核心组件
from L_SERVICE.market_data_service.services.realtime_kline_service import RealtimeKlineService
from L_SERVICE.market_data_service.services.high_value_analysis_engine import (
    HighValueAnalysisEngine, 
    InvestmentAnalysis, 
    AnalysisLevel,
    ProfessionalSignal,
    TechnicalSignal
)
from L_SERVICE.strategy_service.services.strategy_execution_engine import (
    StrategyExecutionEngine,
    TradingStrategy,
    StrategyType,
    ExecutionMode,
    StrategySignal
)
from L_ADAPTER.broker_adapters.qmt_adapter.qmt_realtime_client import (
    QMTRealtimeClient,
    OrderType,
    OrderStatus,
    Position
)

# 基础数据模型
class TradingMode(str, Enum):
    """交易模式"""
    SIMULATION = "simulation"      # 模拟交易
    REAL_TRADING = "real_trading" # 实盘交易
    PAPER_TRADING = "paper"       # 纸面交易
    BACKTEST = "backtest"         # 回测模式

class UnifiedOrderType(str, Enum):
    """统一订单类型"""
    MARKET_BUY = "market_buy"         # 市价买入
    MARKET_SELL = "market_sell"       # 市价卖出
    LIMIT_BUY = "limit_buy"           # 限价买入
    LIMIT_SELL = "limit_sell"         # 限价卖出
    STOP_LOSS = "stop_loss"           # 止损单
    TAKE_PROFIT = "take_profit"       # 止盈单
    CONDITIONAL = "conditional"        # 条件单

class TradingDecision(BaseModel):
    """交易决策"""
    symbol: str
    action: str  # BUY, SELL, HOLD
    quantity: int
    price: Optional[Decimal] = None
    order_type: UnifiedOrderType
    confidence: float = Field(ge=0, le=1)
    reason: str
    analysis_source: str  # 'technical', 'professional', 'combined'
    risk_level: str = Field(default="medium")
    expected_return: Optional[float] = None
    max_drawdown: Optional[float] = None

class UnifiedOrder(BaseModel):
    """统一订单模型"""
    order_id: str
    symbol: str
    order_type: UnifiedOrderType
    quantity: int
    price: Optional[Decimal] = None
    filled_quantity: int = 0
    avg_fill_price: Optional[Decimal] = None
    status: str
    created_time: datetime
    updated_time: datetime
    strategy_id: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)

class TradingSession(BaseModel):
    """交易会话"""
    session_id: str
    mode: TradingMode
    strategies: List[str] = Field(default_factory=list)
    active_orders: List[str] = Field(default_factory=list)
    positions: Dict[str, Any] = Field(default_factory=dict)
    performance: Dict[str, float] = Field(default_factory=dict)
    started_at: datetime
    status: str = "active"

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

class UnifiedTradingInterface:
    """统一交易接口 - Phase 4-5核心组件"""
    
    def __init__(self, account_id: str = "8886163456"):
        """初始化统一交易接口"""
        self.account_id = account_id
        self.logger = logging.getLogger(f"{__name__}.UnifiedTradingInterface")
        
        # 初始化Phase 4-5核心组件
        self.qmt_client = QMTRealtimeClient(account_id)
        self.kline_service = RealtimeKlineService()
        self.analysis_engine = HighValueAnalysisEngine()
        self.strategy_engine = StrategyExecutionEngine()
        
        # 交易状态管理
        self.active_sessions: Dict[str, TradingSession] = {}
        self.order_history: Dict[str, UnifiedOrder] = {}
        self.position_manager: Dict[str, Any] = {}
        
        # 配置参数
        self.default_analysis_level = AnalysisLevel.ENHANCED
        self.risk_management_enabled = True
        self.max_position_size = Decimal("100000")  # 最大持仓金额
        
        self.logger.info(f"统一交易接口初始化完成 - 账户: {account_id}")

    async def initialize(self) -> DataResponse:
        """初始化所有组件"""
        try:
            self.logger.info("初始化统一交易接口组件...")
            
            # 初始化各个组件
            tasks = [
                self.qmt_client.initialize(),
                self.analysis_engine.initialize(),
                self.strategy_engine.initialize()
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 检查初始化结果
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    self.logger.error(f"组件{i}初始化失败: {result}")
                    return DataResponse(False, message=f"组件初始化失败: {result}")
            
            self.logger.info("统一交易接口初始化成功")
            return DataResponse(True, message="统一交易接口初始化成功")
            
        except Exception as e:
            self.logger.error(f"统一交易接口初始化失败: {e}")
            return DataResponse(False, message=f"初始化失败: {e}")

    async def create_trading_session(
        self, 
        session_id: str,
        mode: TradingMode = TradingMode.SIMULATION,
        strategies: Optional[List[str]] = None
    ) -> DataResponse:
        """创建交易会话"""
        try:
            if session_id in self.active_sessions:
                return DataResponse(False, message=f"交易会话 {session_id} 已存在")
            
            session = TradingSession(
                session_id=session_id,
                mode=mode,
                strategies=strategies or [],
                started_at=datetime.now()
            )
            
            self.active_sessions[session_id] = session
            self.logger.info(f"创建交易会话: {session_id}, 模式: {mode}")
            
            return DataResponse(True, data=session.dict(), message=f"交易会话 {session_id} 创建成功")
            
        except Exception as e:
            self.logger.error(f"创建交易会话失败: {e}")
            return DataResponse(False, message=f"创建交易会话失败: {e}")

    async def get_trading_decision(
        self, 
        symbol: str,
        analysis_level: AnalysisLevel = None,
        strategy_ids: Optional[List[str]] = None
    ) -> DataResponse:
        """获取交易决策 - 集成高价值分析"""
        try:
            analysis_level = analysis_level or self.default_analysis_level
            self.logger.info(f"生成交易决策: {symbol}, 分析级别: {analysis_level}")
            
            # 获取综合投资分析
            analysis_result = await self.analysis_engine.get_comprehensive_investment_analysis(
                symbol, analysis_level
            )
            
            if not analysis_result.success:
                return DataResponse(False, message=f"获取分析数据失败: {analysis_result.message}")
            
            analysis: InvestmentAnalysis = analysis_result.data
            
            # 基于分析结果生成交易决策
            decision = await self._generate_trading_decision(analysis, strategy_ids)
            
            self.logger.info(f"生成交易决策成功: {symbol} - {decision.action}")
            return DataResponse(True, data=decision.dict(), message="交易决策生成成功")
            
        except Exception as e:
            self.logger.error(f"生成交易决策失败: {e}")
            return DataResponse(False, message=f"生成交易决策失败: {e}")

    async def _generate_trading_decision(
        self, 
        analysis: InvestmentAnalysis,
        strategy_ids: Optional[List[str]] = None
    ) -> TradingDecision:
        """基于分析结果生成交易决策"""
        
        # 综合评分计算
        professional_score = analysis.professional_analysis.overall_score if analysis.professional_analysis else 0.5
        technical_score = analysis.technical_analysis.overall_score if analysis.technical_analysis else 0.5
        
        # 如果有策略信号，也纳入考虑
        strategy_score = 0.5
        if strategy_ids:
            strategy_signals = []
            for strategy_id in strategy_ids:
                signal_result = await self.strategy_engine.generate_signal(strategy_id, analysis.symbol)
                if signal_result.success:
                    strategy_signals.append(signal_result.data)
            
            if strategy_signals:
                strategy_score = sum(s.strength for s in strategy_signals) / len(strategy_signals)
        
        # 综合评分 (专业分析40%, 技术分析40%, 策略信号20%)
        combined_score = (professional_score * 0.4 + technical_score * 0.4 + strategy_score * 0.2)
        
        # 决策逻辑
        if combined_score >= 0.7:
            action = "BUY"
            order_type = UnifiedOrderType.MARKET_BUY
            confidence = min(combined_score, 0.95)
        elif combined_score <= 0.3:
            action = "SELL" 
            order_type = UnifiedOrderType.MARKET_SELL
            confidence = min(1 - combined_score, 0.95)
        else:
            action = "HOLD"
            order_type = UnifiedOrderType.LIMIT_BUY  # 默认类型
            confidence = 0.5
        
        # 计算建议数量 (基于风险管理)
        suggested_quantity = await self._calculate_position_size(
            analysis.symbol, analysis.current_price, combined_score
        )
        
        return TradingDecision(
            symbol=analysis.symbol,
            action=action,
            quantity=suggested_quantity,
            price=analysis.current_price,
            order_type=order_type,
            confidence=confidence,
            reason=f"综合分析评分: {combined_score:.3f}",
            analysis_source="combined",
            risk_level=self._assess_risk_level(combined_score),
            expected_return=analysis.professional_analysis.expected_return if analysis.professional_analysis else None,
            max_drawdown=analysis.technical_analysis.risk_metrics.get('max_drawdown') if analysis.technical_analysis else None
        )

    async def _calculate_position_size(self, symbol: str, price: Decimal, confidence: float) -> int:
        """计算头寸规模"""
        try:
            # 基础头寸计算
            base_amount = min(self.max_position_size * Decimal(str(confidence)), self.max_position_size * Decimal("0.1"))
            
            # 转换为股数 (100股的整数倍)
            shares = int(base_amount / price / 100) * 100
            
            return max(shares, 100)  # 最小100股
            
        except Exception:
            return 100  # 默认最小数量

    def _assess_risk_level(self, score: float) -> str:
        """评估风险等级"""
        if score >= 0.8 or score <= 0.2:
            return "high"
        elif score >= 0.6 or score <= 0.4:
            return "medium"
        else:
            return "low"

    async def execute_trading_decision(
        self, 
        session_id: str,
        decision: TradingDecision,
        execution_mode: ExecutionMode = ExecutionMode.IMMEDIATE
    ) -> DataResponse:
        """执行交易决策"""
        try:
            if session_id not in self.active_sessions:
                return DataResponse(False, message=f"交易会话 {session_id} 不存在")
            
            session = self.active_sessions[session_id]
            
            # 风险检查
            if self.risk_management_enabled:
                risk_check = await self._perform_risk_check(decision, session)
                if not risk_check.success:
                    return risk_check
            
            # 根据交易模式执行
            if session.mode == TradingMode.REAL_TRADING:
                result = await self._execute_real_order(decision)
            elif session.mode == TradingMode.SIMULATION:
                result = await self._execute_simulation_order(decision)
            else:
                result = DataResponse(False, message=f"不支持的交易模式: {session.mode}")
            
            if result.success:
                # 更新会话状态
                order = result.data
                session.active_orders.append(order.order_id)
                self.order_history[order.order_id] = order
                
                self.logger.info(f"执行交易决策成功: {decision.symbol} - {decision.action}")
            
            return result
            
        except Exception as e:
            self.logger.error(f"执行交易决策失败: {e}")
            return DataResponse(False, message=f"执行交易决策失败: {e}")

    async def _perform_risk_check(self, decision: TradingDecision, session: TradingSession) -> DataResponse:
        """执行风险检查"""
        try:
            # 检查持仓规模
            current_position_value = sum(
                pos.get('value', 0) for pos in session.positions.values()
            )
            
            if decision.action == "BUY":
                new_position_value = current_position_value + (decision.quantity * float(decision.price or 0))
                if new_position_value > float(self.max_position_size):
                    return DataResponse(False, message="超过最大持仓限制")
            
            # 检查风险等级
            if decision.risk_level == "high" and decision.confidence < 0.8:
                return DataResponse(False, message="高风险交易需要更高信心度")
            
            # 检查最大回撤
            if decision.max_drawdown and decision.max_drawdown > 0.2:
                return DataResponse(False, message="预期最大回撤过高")
            
            return DataResponse(True, message="风险检查通过")
            
        except Exception as e:
            return DataResponse(False, message=f"风险检查失败: {e}")

    async def _execute_real_order(self, decision: TradingDecision) -> DataResponse:
        """执行真实订单"""
        try:
            # 转换为QMT订单类型
            qmt_order_type = self._convert_to_qmt_order_type(decision.order_type)
            
            # 执行QMT交易
            if decision.action == "BUY":
                result = await self.qmt_client.place_order(
                    decision.symbol, 
                    qmt_order_type, 
                    decision.quantity,
                    decision.price
                )
            elif decision.action == "SELL":
                result = await self.qmt_client.place_order(
                    decision.symbol,
                    qmt_order_type,
                    decision.quantity, 
                    decision.price
                )
            else:
                return DataResponse(False, message=f"不支持的操作: {decision.action}")
            
            if result.success:
                # 创建统一订单记录
                order = UnifiedOrder(
                    order_id=result.data.get('order_id', f"order_{datetime.now().strftime('%Y%m%d_%H%M%S')}"),
                    symbol=decision.symbol,
                    order_type=decision.order_type,
                    quantity=decision.quantity,
                    price=decision.price,
                    status="submitted",
                    created_time=datetime.now(),
                    updated_time=datetime.now(),
                    metadata={"decision": decision.dict()}
                )
                
                return DataResponse(True, data=order, message="真实订单执行成功")
            else:
                return DataResponse(False, message=f"QMT订单执行失败: {result.message}")
                
        except Exception as e:
            return DataResponse(False, message=f"真实订单执行失败: {e}")

    async def _execute_simulation_order(self, decision: TradingDecision) -> DataResponse:
        """执行模拟订单"""
        try:
            # 模拟订单立即成交
            order = UnifiedOrder(
                order_id=f"sim_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{decision.symbol}",
                symbol=decision.symbol,
                order_type=decision.order_type,
                quantity=decision.quantity,
                price=decision.price,
                filled_quantity=decision.quantity,
                avg_fill_price=decision.price,
                status="filled",
                created_time=datetime.now(),
                updated_time=datetime.now(),
                metadata={"simulation": True, "decision": decision.dict()}
            )
            
            return DataResponse(True, data=order, message="模拟订单执行成功")
            
        except Exception as e:
            return DataResponse(False, message=f"模拟订单执行失败: {e}")

    def _convert_to_qmt_order_type(self, unified_type: UnifiedOrderType) -> OrderType:
        """转换为QMT订单类型"""
        mapping = {
            UnifiedOrderType.MARKET_BUY: OrderType.MARKET_BUY,
            UnifiedOrderType.MARKET_SELL: OrderType.MARKET_SELL,
            UnifiedOrderType.LIMIT_BUY: OrderType.LIMIT_BUY,
            UnifiedOrderType.LIMIT_SELL: OrderType.LIMIT_SELL,
        }
        return mapping.get(unified_type, OrderType.LIMIT_BUY)

    async def get_session_status(self, session_id: str) -> DataResponse:
        """获取交易会话状态"""
        try:
            if session_id not in self.active_sessions:
                return DataResponse(False, message=f"交易会话 {session_id} 不存在")
            
            session = self.active_sessions[session_id]
            
            # 获取详细状态信息
            status_info = {
                "session": session.dict(),
                "active_orders_count": len(session.active_orders),
                "positions_count": len(session.positions),
                "recent_orders": [
                    self.order_history[order_id].dict() 
                    for order_id in session.active_orders[-10:]  # 最近10个订单
                    if order_id in self.order_history
                ]
            }
            
            return DataResponse(True, data=status_info, message="获取会话状态成功")
            
        except Exception as e:
            return DataResponse(False, message=f"获取会话状态失败: {e}")

    async def get_market_overview(self, symbols: List[str]) -> DataResponse:
        """获取市场概览 - 集成Phase 4-5功能"""
        try:
            overview_data = {}
            
            for symbol in symbols:
                # 获取实时K线数据
                kline_result = await self.kline_service.get_realtime_kline(symbol)
                
                # 获取快速分析
                analysis_result = await self.analysis_engine.get_comprehensive_investment_analysis(
                    symbol, AnalysisLevel.BASIC
                )
                
                overview_data[symbol] = {
                    "current_price": kline_result.data.get('close') if kline_result.success else None,
                    "change_pct": kline_result.data.get('change_pct') if kline_result.success else None,
                    "volume": kline_result.data.get('volume') if kline_result.success else None,
                    "analysis_score": analysis_result.data.professional_analysis.overall_score if (analysis_result.success and analysis_result.data.professional_analysis) else None,
                    "technical_score": analysis_result.data.technical_analysis.overall_score if (analysis_result.success and analysis_result.data.technical_analysis) else None
                }
            
            return DataResponse(True, data=overview_data, message="市场概览获取成功")
            
        except Exception as e:
            return DataResponse(False, message=f"获取市场概览失败: {e}")

    async def health_check(self) -> DataResponse:
        """健康检查"""
        try:
            health_status = {
                "unified_interface": "healthy",
                "active_sessions": len(self.active_sessions),
                "total_orders": len(self.order_history),
                "components": {}
            }
            
            # 检查各个组件状态
            try:
                qmt_health = await self.qmt_client.health_check()
                health_status["components"]["qmt_client"] = "healthy" if qmt_health.success else "unhealthy"
            except:
                health_status["components"]["qmt_client"] = "unhealthy"
            
            try:
                analysis_health = await self.analysis_engine.health_check()
                health_status["components"]["analysis_engine"] = "healthy" if analysis_health.success else "unhealthy"
            except:
                health_status["components"]["analysis_engine"] = "unhealthy"
            
            try:
                strategy_health = await self.strategy_engine.health_check()
                health_status["components"]["strategy_engine"] = "healthy" if strategy_health.success else "unhealthy"
            except:
                health_status["components"]["strategy_engine"] = "unhealthy"
            
            return DataResponse(True, data=health_status, message="统一交易接口运行正常")
            
        except Exception as e:
            return DataResponse(False, message=f"健康检查失败: {e}")

    async def close_session(self, session_id: str) -> DataResponse:
        """关闭交易会话"""
        try:
            if session_id not in self.active_sessions:
                return DataResponse(False, message=f"交易会话 {session_id} 不存在")
            
            session = self.active_sessions[session_id]
            session.status = "closed"
            
            # 这里可以添加清理逻辑，如撤销未成交订单等
            
            del self.active_sessions[session_id]
            self.logger.info(f"交易会话 {session_id} 已关闭")
            
            return DataResponse(True, message=f"交易会话 {session_id} 关闭成功")
            
        except Exception as e:
            return DataResponse(False, message=f"关闭交易会话失败: {e}")