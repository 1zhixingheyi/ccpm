"""
风控服务API控制器
====================================

File Version: v1.0
Created Date: 2025-08-30
Author: Claude-Sonnet4 (P1级功能开发)
Purpose: 风控服务API端点控制器
Dependencies: fastapi、pydantic、typing
Status: Development

Description:
    提供风控服务的REST API接口：
    1. VaR计算API
    2. CVaR计算API
    3. 风险监控API
    4. 风险报告API

Change History:
- v1.0 (2025-08-30): 初始版本，实现风控API控制器
"""

from datetime import datetime, date
from typing import Dict, List, Optional, Any
import logging

from fastapi import APIRouter, HTTPException, Depends, Query, Path
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, ConfigDict

from L_SERVICE.api.models.api_models import (
    APIRequest,
    APIResponse,
    APIStatus,
    ErrorCode,
    ErrorResponse,
    create_success_response,
    create_error_response
)
from L_SERVICE.risk_service.services.var_calculator import VarCalculatorService, VarMethod
from L_SERVICE.risk_service.models.risk_models import RiskMetrics, PortfolioRisk
from L_SERVICE.base.services.service_registry import ServiceRegistry


# 路由器实例
risk_router = APIRouter(
    prefix="/api/v1/risk",
    tags=["风控服务"],
    responses={404: {"description": "Not found"}}
)

logger = logging.getLogger(__name__)


# ============ 请求模型 ============

class VarCalculationRequest(APIRequest):
    """VaR计算请求"""
    portfolio_id: str = Field(description="组合ID", example="portfolio_001")
    confidence: Optional[float] = Field(
        default=0.95,
        ge=0.01,
        le=0.99,
        description="置信度"
    )
    horizon: Optional[int] = Field(
        default=1,
        ge=1,
        le=30,
        description="时间跨度(天)"
    )
    method: Optional[VarMethod] = Field(
        default=VarMethod.PARAMETRIC,
        description="计算方法"
    )


class CVarCalculationRequest(APIRequest):
    """CVaR计算请求"""
    portfolio_id: str = Field(description="组合ID", example="portfolio_001")
    confidence: Optional[float] = Field(
        default=0.95,
        ge=0.01,
        le=0.99,
        description="置信度"
    )
    horizon: Optional[int] = Field(
        default=1,
        ge=1,
        le=30,
        description="时间跨度(天)"
    )


class ComponentVarRequest(APIRequest):
    """成分VaR计算请求"""
    portfolio_id: str = Field(description="组合ID")
    confidence: Optional[float] = Field(default=0.95, description="置信度")


class StressTestRequest(APIRequest):
    """压力测试请求"""
    portfolio_id: str = Field(description="组合ID")
    scenarios: List[Dict[str, Any]] = Field(description="压力情景列表")


# ============ 响应模型 ============

class VarCalculationResponse(BaseModel):
    """VaR计算响应"""
    portfolio_id: str = Field(description="组合ID")
    var_value: float = Field(description="VaR绝对值")
    var_pct: float = Field(description="VaR百分比")
    confidence_level: float = Field(description="置信度")
    time_horizon_days: int = Field(description="时间跨度")
    calculation_method: str = Field(description="计算方法")
    calculation_time: str = Field(description="计算时间")
    portfolio_value: float = Field(description="组合总价值")
    additional_metrics: Optional[Dict[str, Any]] = Field(
        default=None,
        description="附加指标"
    )


class CVarCalculationResponse(BaseModel):
    """CVaR计算响应"""
    portfolio_id: str = Field(description="组合ID")
    cvar_value: float = Field(description="CVaR绝对值")
    cvar_pct: float = Field(description="CVaR百分比")
    var_value: float = Field(description="VaR绝对值")
    var_pct: float = Field(description="VaR百分比")
    tail_expectation_ratio: float = Field(description="尾部期望比率")
    confidence_level: float = Field(description="置信度")
    time_horizon_days: int = Field(description="时间跨度")
    sample_size: int = Field(description="样本大小")
    tail_observations: int = Field(description="尾部观察数量")


class ComponentVarResponse(BaseModel):
    """成分VaR响应"""
    portfolio_summary: Dict[str, Any] = Field(description="组合汇总信息")
    component_vars: Dict[str, Dict[str, float]] = Field(description="成分VaR详情")


class RiskHealthResponse(BaseModel):
    """风控健康检查响应"""
    service_name: str = Field(description="服务名称")
    status: str = Field(description="服务状态")
    var_calculator_status: Dict[str, Any] = Field(description="VaR计算器状态")
    supported_methods: List[str] = Field(description="支持的计算方法")
    cache_status: Dict[str, Any] = Field(description="缓存状态")


# ============ 依赖注入 ============

async def get_var_calculator() -> VarCalculatorService:
    """获取VaR计算服务实例"""
    try:
        # 从服务注册中心获取服务
        service_registry = ServiceRegistry()
        var_service = await service_registry.get_service("var_calculator")
        
        if var_service is None:
            # 如果服务未注册，创建默认实例
            config = {
                "default_confidence": 0.95,
                "default_horizon": 1,
                "monte_carlo_simulations": 10000,
                "historical_window": 252,
                "cache_ttl_seconds": 1800
            }
            var_service = VarCalculatorService(config)
            await var_service.initialize()
        
        return var_service
    except Exception as e:
        logger.error(f"获取VaR计算服务失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"风控服务不可用: {e}"
        )


# ============ API端点 ============

@risk_router.post("/var/calculate", response_model=APIResponse[VarCalculationResponse])
async def calculate_var(
    request: VarCalculationRequest,
    var_service: VarCalculatorService = Depends(get_var_calculator)
) -> APIResponse[VarCalculationResponse]:
    """
    计算组合VaR值
    
    计算指定组合在给定置信度和时间跨度下的风险价值(VaR)。
    支持多种计算方法：参数法、历史模拟法、蒙特卡洛模拟法等。
    
    Args:
        request: VaR计算请求参数
        
    Returns:
        APIResponse[VarCalculationResponse]: VaR计算结果
        
    Raises:
        HTTPException: 计算失败时抛出异常
    """
    start_time = datetime.now()
    
    try:
        logger.info(f"开始VaR计算: {request.portfolio_id}")
        
        # 调用VaR计算服务
        var_result = await var_service.calculate_portfolio_var(
            portfolio_id=request.portfolio_id,
            confidence=request.confidence,
            horizon=request.horizon,
            method=request.method
        )
        
        # 构造响应数据
        response_data = VarCalculationResponse(
            portfolio_id=var_result['portfolio_id'],
            var_value=var_result['var_value'],
            var_pct=var_result['var_pct'],
            confidence_level=var_result['confidence_level'],
            time_horizon_days=var_result['time_horizon_days'],
            calculation_method=var_result['calculation_method'],
            calculation_time=var_result['calculation_time'],
            portfolio_value=var_result['portfolio_value'],
            additional_metrics={
                k: v for k, v in var_result.items()
                if k not in ['portfolio_id', 'var_value', 'var_pct', 
                           'confidence_level', 'time_horizon_days', 
                           'calculation_method', 'calculation_time', 
                           'portfolio_value']
            }
        )
        
        processing_time = (datetime.now() - start_time).total_seconds() * 1000
        
        return create_success_response(
            data=response_data,
            message="VaR计算完成",
            request_id=request.request_id,
            processing_time_ms=processing_time
        )
        
    except Exception as e:
        logger.error(f"VaR计算失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"VaR计算失败: {str(e)}"
        )


@risk_router.post("/cvar/calculate", response_model=APIResponse[CVarCalculationResponse])
async def calculate_cvar(
    request: CVarCalculationRequest,
    var_service: VarCalculatorService = Depends(get_var_calculator)
) -> APIResponse[CVarCalculationResponse]:
    """
    计算组合CVaR值
    
    计算指定组合的条件风险价值(CVaR)，也称为期望缺口(Expected Shortfall)。
    CVaR衡量超过VaR阈值的平均损失。
    
    Args:
        request: CVaR计算请求参数
        
    Returns:
        APIResponse[CVarCalculationResponse]: CVaR计算结果
    """
    start_time = datetime.now()
    
    try:
        logger.info(f"开始CVaR计算: {request.portfolio_id}")
        
        # 调用CVaR计算服务
        cvar_result = await var_service.calculate_portfolio_cvar(
            portfolio_id=request.portfolio_id,
            confidence=request.confidence,
            horizon=request.horizon
        )
        
        # 构造响应数据
        response_data = CVarCalculationResponse(
            portfolio_id=cvar_result['portfolio_id'],
            cvar_value=cvar_result['cvar_value'],
            cvar_pct=cvar_result['cvar_pct'],
            var_value=cvar_result['var_value'],
            var_pct=cvar_result['var_pct'],
            tail_expectation_ratio=cvar_result['tail_expectation_ratio'],
            confidence_level=cvar_result['confidence_level'],
            time_horizon_days=cvar_result['time_horizon_days'],
            sample_size=cvar_result['sample_size'],
            tail_observations=cvar_result['tail_observations']
        )
        
        processing_time = (datetime.now() - start_time).total_seconds() * 1000
        
        return create_success_response(
            data=response_data,
            message="CVaR计算完成",
            request_id=request.request_id,
            processing_time_ms=processing_time
        )
        
    except Exception as e:
        logger.error(f"CVaR计算失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"CVaR计算失败: {str(e)}"
        )


@risk_router.post("/var/component", response_model=APIResponse[ComponentVarResponse])
async def calculate_component_var(
    request: ComponentVarRequest,
    var_service: VarCalculatorService = Depends(get_var_calculator)
) -> APIResponse[ComponentVarResponse]:
    """
    计算成分VaR
    
    计算组合中各个资产对总VaR的贡献度，帮助识别主要风险来源。
    
    Args:
        request: 成分VaR计算请求
        
    Returns:
        APIResponse[ComponentVarResponse]: 成分VaR计算结果
    """
    start_time = datetime.now()
    
    try:
        logger.info(f"开始成分VaR计算: {request.portfolio_id}")
        
        # 调用成分VaR计算服务
        component_result = await var_service.calculate_component_var(
            portfolio_id=request.portfolio_id,
            confidence=request.confidence
        )
        
        # 分离组合汇总信息和成分详情
        portfolio_summary = component_result.pop('_portfolio_summary', {})
        component_vars = component_result
        
        response_data = ComponentVarResponse(
            portfolio_summary=portfolio_summary,
            component_vars=component_vars
        )
        
        processing_time = (datetime.now() - start_time).total_seconds() * 1000
        
        return create_success_response(
            data=response_data,
            message="成分VaR计算完成",
            request_id=request.request_id,
            processing_time_ms=processing_time
        )
        
    except Exception as e:
        logger.error(f"成分VaR计算失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"成分VaR计算失败: {str(e)}"
        )


@risk_router.post("/stress-test", response_model=APIResponse[Dict[str, Dict[str, Any]]])
async def run_stress_test(
    request: StressTestRequest,
    var_service: VarCalculatorService = Depends(get_var_calculator)
) -> APIResponse[Dict[str, Dict[str, Any]]]:
    """
    运行压力测试
    
    在指定的压力情景下计算组合的VaR，评估极端市场条件下的风险暴露。
    
    Args:
        request: 压力测试请求
        
    Returns:
        APIResponse[Dict[str, Dict[str, Any]]]: 压力测试结果
    """
    start_time = datetime.now()
    
    try:
        logger.info(f"开始压力测试: {request.portfolio_id}")
        
        # 调用压力测试服务
        stress_result = await var_service.calculate_stress_test_var(
            portfolio_id=request.portfolio_id,
            stress_scenarios=request.scenarios
        )
        
        processing_time = (datetime.now() - start_time).total_seconds() * 1000
        
        return create_success_response(
            data=stress_result,
            message="压力测试完成",
            request_id=request.request_id,
            processing_time_ms=processing_time
        )
        
    except Exception as e:
        logger.error(f"压力测试失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"压力测试失败: {str(e)}"
        )


@risk_router.get("/health", response_model=APIResponse[RiskHealthResponse])
async def check_risk_service_health(
    var_service: VarCalculatorService = Depends(get_var_calculator)
) -> APIResponse[RiskHealthResponse]:
    """
    风控服务健康检查
    
    检查风控服务各组件的运行状态和性能指标。
    
    Returns:
        APIResponse[RiskHealthResponse]: 健康检查结果
    """
    try:
        # 获取VaR计算器健康状态
        var_health = await var_service.health_check()
        
        # 构造健康检查响应
        health_data = RiskHealthResponse(
            service_name="risk_service",
            status="healthy" if var_health.get('status') == 'healthy' else "unhealthy",
            var_calculator_status=var_health,
            supported_methods=[method.value for method in VarMethod],
            cache_status={
                "cache_size": var_health.get('cache_size', 0),
                "cache_enabled": True
            }
        )
        
        return create_success_response(
            data=health_data,
            message="风控服务运行正常"
        )
        
    except Exception as e:
        logger.error(f"风控服务健康检查失败: {e}")
        health_data = RiskHealthResponse(
            service_name="risk_service", 
            status="unhealthy",
            var_calculator_status={"error": str(e)},
            supported_methods=[],
            cache_status={"error": "无法检查缓存状态"}
        )
        
        return APIResponse[RiskHealthResponse](
            status=APIStatus.ERROR,
            message=f"风控服务异常: {str(e)}",
            data=health_data
        )


@risk_router.get("/methods", response_model=APIResponse[List[str]])
async def get_supported_var_methods() -> APIResponse[List[str]]:
    """
    获取支持的VaR计算方法
    
    Returns:
        APIResponse[List[str]]: 支持的计算方法列表
    """
    methods = [method.value for method in VarMethod]
    
    return create_success_response(
        data=methods,
        message="获取VaR计算方法成功"
    )


# ============ 异常处理器 ============

@risk_router.exception_handler(ValueError)
async def handle_value_error(request, exc: ValueError):
    """处理参数错误"""
    return JSONResponse(
        status_code=400,
        content=create_error_response(
            error_code=ErrorCode.VALIDATION_ERROR,
            error_message=f"参数错误: {str(exc)}"
        ).model_dump()
    )


@risk_router.exception_handler(Exception)
async def handle_general_exception(request, exc: Exception):
    """处理通用异常"""
    logger.error(f"风控API异常: {exc}", exc_info=True)
    
    return JSONResponse(
        status_code=500,
        content=create_error_response(
            error_code=ErrorCode.INTERNAL_ERROR,
            error_message=f"内部服务错误: {str(exc)}"
        ).model_dump()
    )