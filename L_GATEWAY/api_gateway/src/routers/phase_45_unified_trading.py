"""
Phase 4-5 统一交易API路由 - QMT实时交易+高价值分析双重实施

Version: v1.0 - Phase 4-5 双重实施版
Created: 2025-08-31
Purpose: Phase 4-5统一交易功能的网关层API路由定义

Description:
    Phase 4-5统一交易API路由，提供完整的交易和分析接口：
    - QMT实时交易接口
    - 高价值分析接口
    - 统一交易决策接口
    - 策略执行管理接口
    - 风险控制接口
    - 交易会话管理接口

Architecture: 五层架构 - L_GATEWAY/api_gateway
Dependencies: 
    - 统一交易接口 (L_SERVICE)
    - 高价值分析引擎 (L_SERVICE)
    - 风险控制系统 (L_SERVICE)
    - 策略执行引擎 (L_SERVICE)
"""

from datetime import datetime
from typing import List, Dict, Any, Optional
from decimal import Decimal

from fastapi import APIRouter, HTTPException, Depends, Query, Path, Body
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

# 导入Phase 4-5核心服务
from L_SERVICE.trading_service.unified_trading_interface import (
    UnifiedTradingInterface,
    TradingMode,
    UnifiedOrderType,
    TradingDecision,
    TradingSession,
    UnifiedOrder
)
from L_SERVICE.market_data_service.services.high_value_analysis_engine import (
    HighValueAnalysisEngine,
    AnalysisLevel,
    InvestmentAnalysis
)
from L_SERVICE.risk_service.advanced_risk_control_system import (
    AdvancedRiskControlSystem,
    RiskLevel,
    RiskAlert,
    PortfolioRisk
)
from L_SERVICE.strategy_service.services.strategy_execution_engine import (
    StrategyExecutionEngine,
    StrategyType,
    ExecutionMode
)

# API请求/响应模型
class TradingSessionRequest(BaseModel):
    """创建交易会话请求"""
    session_id: str = Field(..., description="会话ID")
    mode: TradingMode = Field(default=TradingMode.SIMULATION, description="交易模式")
    strategies: List[str] = Field(default_factory=list, description="策略列表")

class TradingDecisionRequest(BaseModel):
    """交易决策请求"""
    symbol: str = Field(..., description="股票代码")
    analysis_level: AnalysisLevel = Field(default=AnalysisLevel.STANDARD, description="分析级别")
    strategy_ids: Optional[List[str]] = Field(default=None, description="策略ID列表")

class ExecuteTradeRequest(BaseModel):
    """执行交易请求"""
    session_id: str = Field(..., description="交易会话ID")
    decision: Dict[str, Any] = Field(..., description="交易决策")
    execution_mode: ExecutionMode = Field(default=ExecutionMode.IMMEDIATE, description="执行模式")

class StrategyCreateRequest(BaseModel):
    """创建策略请求"""
    name: str = Field(..., description="策略名称")
    strategy_type: StrategyType = Field(..., description="策略类型")
    symbols: List[str] = Field(..., description="交易标的")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="策略参数")

class RiskLimitsUpdateRequest(BaseModel):
    """风险限制更新请求"""
    limits: Dict[str, Any] = Field(..., description="新的风险限制")

class AnalysisRequest(BaseModel):
    """分析请求"""
    symbol: str = Field(..., description="股票代码")
    analysis_level: AnalysisLevel = Field(default=AnalysisLevel.STANDARD, description="分析级别")

class MarketOverviewRequest(BaseModel):
    """市场概览请求"""
    symbols: List[str] = Field(..., description="股票代码列表")

# 创建路由器
router = APIRouter(
    prefix="/api/v1/phase45",
    tags=["Phase 4-5 统一交易"],
    responses={404: {"description": "Not found"}}
)

# 全局服务实例
trading_interface = UnifiedTradingInterface()
analysis_engine = HighValueAnalysisEngine()
risk_system = AdvancedRiskControlSystem()
strategy_engine = StrategyExecutionEngine()

@router.on_event("startup")
async def startup_event():
    """服务启动时初始化"""
    try:
        # 初始化所有服务
        await trading_interface.initialize()
        await analysis_engine.initialize()
        await risk_system.initialize()
        await strategy_engine.initialize()
        
        print("Phase 4-5 统一交易API服务初始化完成")
    except Exception as e:
        print(f"Phase 4-5 服务初始化失败: {e}")

@router.on_event("shutdown")
async def shutdown_event():
    """服务关闭时清理"""
    try:
        await risk_system.stop_monitoring()
        print("Phase 4-5 统一交易API服务已关闭")
    except Exception as e:
        print(f"Phase 4-5 服务关闭失败: {e}")

# ===================== 交易会话管理接口 =====================

@router.post("/sessions", summary="创建交易会话")
async def create_trading_session(request: TradingSessionRequest):
    """创建新的交易会话"""
    try:
        result = await trading_interface.create_trading_session(
            session_id=request.session_id,
            mode=request.mode,
            strategies=request.strategies
        )
        
        if result.success:
            return JSONResponse(
                status_code=200,
                content={
                    "success": True,
                    "message": result.message,
                    "data": result.data,
                    "timestamp": result.timestamp.isoformat()
                }
            )
        else:
            raise HTTPException(status_code=400, detail=result.message)
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建交易会话失败: {str(e)}")

@router.get("/sessions/{session_id}", summary="获取交易会话状态")
async def get_session_status(session_id: str = Path(..., description="会话ID")):
    """获取指定交易会话的状态信息"""
    try:
        result = await trading_interface.get_session_status(session_id)
        
        if result.success:
            return JSONResponse(
                status_code=200,
                content={
                    "success": True,
                    "message": result.message,
                    "data": result.data,
                    "timestamp": result.timestamp.isoformat()
                }
            )
        else:
            raise HTTPException(status_code=404, detail=result.message)
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取会话状态失败: {str(e)}")

@router.delete("/sessions/{session_id}", summary="关闭交易会话")
async def close_trading_session(session_id: str = Path(..., description="会话ID")):
    """关闭指定的交易会话"""
    try:
        result = await trading_interface.close_session(session_id)
        
        if result.success:
            return JSONResponse(
                status_code=200,
                content={
                    "success": True,
                    "message": result.message,
                    "timestamp": datetime.now().isoformat()
                }
            )
        else:
            raise HTTPException(status_code=404, detail=result.message)
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"关闭交易会话失败: {str(e)}")

# ===================== 高价值分析接口 =====================

@router.post("/analysis/comprehensive", summary="获取综合投资分析")
async def get_comprehensive_analysis(request: AnalysisRequest):
    """获取股票的综合投资分析"""
    try:
        result = await analysis_engine.get_comprehensive_investment_analysis(
            symbol=request.symbol,
            analysis_level=request.analysis_level
        )
        
        if result.success:
            return JSONResponse(
                status_code=200,
                content={
                    "success": True,
                    "message": result.message,
                    "data": result.data.dict() if hasattr(result.data, 'dict') else result.data,
                    "timestamp": result.timestamp.isoformat()
                }
            )
        else:
            raise HTTPException(status_code=400, detail=result.message)
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取综合分析失败: {str(e)}")

@router.get("/analysis/professional/{symbol}", summary="获取专业数据分析")
async def get_professional_analysis(
    symbol: str = Path(..., description="股票代码"),
    analysis_level: AnalysisLevel = Query(AnalysisLevel.STANDARD, description="分析级别")
):
    """获取基于Tushare专业数据的分析"""
    try:
        result = await analysis_engine.get_professional_data_analysis(symbol)
        
        if result.success:
            return JSONResponse(
                status_code=200,
                content={
                    "success": True,
                    "message": result.message,
                    "data": result.data.dict() if hasattr(result.data, 'dict') else result.data,
                    "timestamp": result.timestamp.isoformat()
                }
            )
        else:
            raise HTTPException(status_code=400, detail=result.message)
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取专业分析失败: {str(e)}")

@router.get("/analysis/technical/{symbol}", summary="获取技术分析")
async def get_technical_analysis(
    symbol: str = Path(..., description="股票代码"),
    timeframe: str = Query("1d", description="时间周期"),
    analysis_level: AnalysisLevel = Query(AnalysisLevel.STANDARD, description="分析级别")
):
    """获取技术分析结果"""
    try:
        result = await analysis_engine.get_technical_analysis(symbol, timeframe, analysis_level)
        
        if result.success:
            return JSONResponse(
                status_code=200,
                content={
                    "success": True,
                    "message": result.message,
                    "data": result.data.dict() if hasattr(result.data, 'dict') else result.data,
                    "timestamp": result.timestamp.isoformat()
                }
            )
        else:
            raise HTTPException(status_code=400, detail=result.message)
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取技术分析失败: {str(e)}")

# ===================== 统一交易决策接口 =====================

@router.post("/trading/decision", summary="获取交易决策")
async def get_trading_decision(request: TradingDecisionRequest):
    """基于综合分析生成交易决策"""
    try:
        result = await trading_interface.get_trading_decision(
            symbol=request.symbol,
            analysis_level=request.analysis_level,
            strategy_ids=request.strategy_ids
        )
        
        if result.success:
            return JSONResponse(
                status_code=200,
                content={
                    "success": True,
                    "message": result.message,
                    "data": result.data,
                    "timestamp": result.timestamp.isoformat()
                }
            )
        else:
            raise HTTPException(status_code=400, detail=result.message)
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取交易决策失败: {str(e)}")

@router.post("/trading/execute", summary="执行交易决策")
async def execute_trading_decision(request: ExecuteTradeRequest):
    """执行交易决策"""
    try:
        # 将字典转换为TradingDecision对象
        decision = TradingDecision(**request.decision)
        
        result = await trading_interface.execute_trading_decision(
            session_id=request.session_id,
            decision=decision,
            execution_mode=request.execution_mode
        )
        
        if result.success:
            return JSONResponse(
                status_code=200,
                content={
                    "success": True,
                    "message": result.message,
                    "data": result.data.dict() if hasattr(result.data, 'dict') else result.data,
                    "timestamp": result.timestamp.isoformat()
                }
            )
        else:
            raise HTTPException(status_code=400, detail=result.message)
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"执行交易决策失败: {str(e)}")

# ===================== 策略管理接口 =====================

@router.post("/strategies", summary="创建交易策略")
async def create_strategy(request: StrategyCreateRequest):
    """创建新的交易策略"""
    try:
        result = await strategy_engine.create_strategy(
            name=request.name,
            strategy_type=request.strategy_type,
            symbols=request.symbols,
            parameters=request.parameters
        )
        
        if result.success:
            return JSONResponse(
                status_code=200,
                content={
                    "success": True,
                    "message": result.message,
                    "data": result.data.dict() if hasattr(result.data, 'dict') else result.data,
                    "timestamp": result.timestamp.isoformat()
                }
            )
        else:
            raise HTTPException(status_code=400, detail=result.message)
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建策略失败: {str(e)}")

@router.get("/strategies", summary="获取策略列表")
async def get_strategies():
    """获取所有交易策略列表"""
    try:
        result = await strategy_engine.get_all_strategies()
        
        if result.success:
            return JSONResponse(
                status_code=200,
                content={
                    "success": True,
                    "message": result.message,
                    "data": [s.dict() if hasattr(s, 'dict') else s for s in result.data],
                    "timestamp": result.timestamp.isoformat()
                }
            )
        else:
            raise HTTPException(status_code=400, detail=result.message)
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取策略列表失败: {str(e)}")

@router.get("/strategies/{strategy_id}", summary="获取策略详情")
async def get_strategy_details(strategy_id: str = Path(..., description="策略ID")):
    """获取指定策略的详细信息"""
    try:
        result = await strategy_engine.get_strategy_details(strategy_id)
        
        if result.success:
            return JSONResponse(
                status_code=200,
                content={
                    "success": True,
                    "message": result.message,
                    "data": result.data.dict() if hasattr(result.data, 'dict') else result.data,
                    "timestamp": result.timestamp.isoformat()
                }
            )
        else:
            raise HTTPException(status_code=404, detail=result.message)
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取策略详情失败: {str(e)}")

@router.post("/strategies/{strategy_id}/start", summary="启动策略")
async def start_strategy(strategy_id: str = Path(..., description="策略ID")):
    """启动指定的交易策略"""
    try:
        result = await strategy_engine.start_strategy(strategy_id)
        
        if result.success:
            return JSONResponse(
                status_code=200,
                content={
                    "success": True,
                    "message": result.message,
                    "timestamp": result.timestamp.isoformat()
                }
            )
        else:
            raise HTTPException(status_code=400, detail=result.message)
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"启动策略失败: {str(e)}")

@router.post("/strategies/{strategy_id}/stop", summary="停止策略")
async def stop_strategy(strategy_id: str = Path(..., description="策略ID")):
    """停止指定的交易策略"""
    try:
        result = await strategy_engine.stop_strategy(strategy_id)
        
        if result.success:
            return JSONResponse(
                status_code=200,
                content={
                    "success": True,
                    "message": result.message,
                    "timestamp": result.timestamp.isoformat()
                }
            )
        else:
            raise HTTPException(status_code=400, detail=result.message)
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"停止策略失败: {str(e)}")

# ===================== 风险控制接口 =====================

@router.get("/risk/report", summary="获取风险报告")
async def get_risk_report():
    """获取当前的风险报告"""
    try:
        result = await risk_system.get_risk_report()
        
        if result.success:
            return JSONResponse(
                status_code=200,
                content={
                    "success": True,
                    "message": result.message,
                    "data": result.data,
                    "timestamp": result.timestamp.isoformat()
                }
            )
        else:
            raise HTTPException(status_code=400, detail=result.message)
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取风险报告失败: {str(e)}")

@router.get("/risk/alerts", summary="获取风险警报")
async def get_risk_alerts(
    resolved: Optional[bool] = Query(None, description="是否包含已解决的警报")
):
    """获取当前的风险警报列表"""
    try:
        # 这里需要风险系统提供获取警报的方法
        alerts = []
        for alert in risk_system.active_alerts.values():
            if resolved is None or alert.resolved == resolved:
                alerts.append(alert.dict())
        
        return JSONResponse(
            status_code=200,
            content={
                "success": True,
                "message": "获取风险警报成功",
                "data": alerts,
                "timestamp": datetime.now().isoformat()
            }
        )
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取风险警报失败: {str(e)}")

@router.post("/risk/alerts/{alert_id}/acknowledge", summary="确认风险警报")
async def acknowledge_risk_alert(alert_id: str = Path(..., description="警报ID")):
    """确认指定的风险警报"""
    try:
        result = await risk_system.acknowledge_alert(alert_id)
        
        if result.success:
            return JSONResponse(
                status_code=200,
                content={
                    "success": True,
                    "message": result.message,
                    "timestamp": result.timestamp.isoformat()
                }
            )
        else:
            raise HTTPException(status_code=404, detail=result.message)
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"确认风险警报失败: {str(e)}")

@router.post("/risk/alerts/{alert_id}/resolve", summary="解决风险警报")
async def resolve_risk_alert(alert_id: str = Path(..., description="警报ID")):
    """解决指定的风险警报"""
    try:
        result = await risk_system.resolve_alert(alert_id)
        
        if result.success:
            return JSONResponse(
                status_code=200,
                content={
                    "success": True,
                    "message": result.message,
                    "timestamp": result.timestamp.isoformat()
                }
            )
        else:
            raise HTTPException(status_code=404, detail=result.message)
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"解决风险警报失败: {str(e)}")

@router.put("/risk/limits", summary="更新风险限制")
async def update_risk_limits(request: RiskLimitsUpdateRequest):
    """更新风险控制限制"""
    try:
        result = await risk_system.update_risk_limits(request.limits)
        
        if result.success:
            return JSONResponse(
                status_code=200,
                content={
                    "success": True,
                    "message": result.message,
                    "timestamp": result.timestamp.isoformat()
                }
            )
        else:
            raise HTTPException(status_code=400, detail=result.message)
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新风险限制失败: {str(e)}")

# ===================== 市场数据接口 =====================

@router.post("/market/overview", summary="获取市场概览")
async def get_market_overview(request: MarketOverviewRequest):
    """获取多只股票的市场概览"""
    try:
        result = await trading_interface.get_market_overview(request.symbols)
        
        if result.success:
            return JSONResponse(
                status_code=200,
                content={
                    "success": True,
                    "message": result.message,
                    "data": result.data,
                    "timestamp": result.timestamp.isoformat()
                }
            )
        else:
            raise HTTPException(status_code=400, detail=result.message)
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取市场概览失败: {str(e)}")

# ===================== 系统健康检查接口 =====================

@router.get("/health", summary="系统健康检查")
async def health_check():
    """检查Phase 4-5所有组件的健康状态"""
    try:
        # 检查各个组件的健康状态
        health_results = {
            "trading_interface": None,
            "analysis_engine": None,
            "risk_system": None,
            "strategy_engine": None
        }
        
        try:
            result = await trading_interface.health_check()
            health_results["trading_interface"] = {
                "status": "healthy" if result.success else "unhealthy",
                "message": result.message,
                "data": result.data if result.success else None
            }
        except Exception as e:
            health_results["trading_interface"] = {
                "status": "unhealthy",
                "message": str(e)
            }
        
        try:
            result = await analysis_engine.health_check()
            health_results["analysis_engine"] = {
                "status": "healthy" if result.success else "unhealthy",
                "message": result.message
            }
        except Exception as e:
            health_results["analysis_engine"] = {
                "status": "unhealthy",
                "message": str(e)
            }
        
        try:
            result = await risk_system.health_check()
            health_results["risk_system"] = {
                "status": "healthy" if result.success else "unhealthy",
                "message": result.message,
                "data": result.data if result.success else None
            }
        except Exception as e:
            health_results["risk_system"] = {
                "status": "unhealthy",
                "message": str(e)
            }
        
        try:
            result = await strategy_engine.health_check()
            health_results["strategy_engine"] = {
                "status": "healthy" if result.success else "unhealthy",
                "message": result.message
            }
        except Exception as e:
            health_results["strategy_engine"] = {
                "status": "unhealthy",
                "message": str(e)
            }
        
        # 判断整体健康状态
        all_healthy = all(
            component["status"] == "healthy" 
            for component in health_results.values()
            if component is not None
        )
        
        return JSONResponse(
            status_code=200 if all_healthy else 503,
            content={
                "success": all_healthy,
                "message": "Phase 4-5系统健康检查完成",
                "data": {
                    "overall_status": "healthy" if all_healthy else "degraded",
                    "components": health_results,
                    "timestamp": datetime.now().isoformat()
                }
            }
        )
        
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "message": f"健康检查失败: {str(e)}",
                "timestamp": datetime.now().isoformat()
            }
        )