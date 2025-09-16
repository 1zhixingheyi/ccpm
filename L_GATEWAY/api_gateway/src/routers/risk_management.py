#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: risk_management.py
Author: lianghuakaifa_v2 开发团队
Created: 2025-08-31
Version: v1.0

Description:
    风险管理服务API路由，提供VaR/CVaR计算、压力测试、风险归因等功能
    
    核心功能:
    - VaR/CVaR风险测量API
    - 压力测试API
    - 风险归因分析API
    - 实时风险监控API
    - 风险报告生成API
"""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from typing import Dict, List, Any, Optional
import logging
from datetime import datetime

# 导入Service Layer接口
try:
    from ....L_SERVICE.risk_service.services.pre_trade_risk import PreTradeRiskService
    from ....L_SERVICE.risk_service.interfaces.risk_interface import RiskCheckResult
    from ....L_SERVICE.risk_service.models.limit_models import PositionLimit, CapitalLimit
except ImportError as e:
    # 开发时的模拟接口
    PreTradeRiskService = None
    RiskCheckResult = None
    logging.warning(f"Risk service not available: {e}")

# 导入Pydantic模型
from pydantic import BaseModel, Field
from typing import Dict, List, Any, Optional

logger = logging.getLogger(__name__)

# 创建路由器
router = APIRouter()

# ==================== 响应模型定义 ====================

class OrderRiskCheckRequest(BaseModel):
    """订单风险检查请求"""
    symbol: str = Field(..., description="股票代码")
    quantity: int = Field(..., description="交易数量")
    price: float = Field(..., description="交易价格")
    side: str = Field(..., description="交易方向 (buy/sell)")
    portfolio_id: Optional[str] = Field(None, description="组合ID")

class RiskCheckResponse(BaseModel):
    """风险检查响应"""
    check_type: str = Field(..., description="检查类型")
    status: str = Field(..., description="检查状态")
    risk_level: str = Field(..., description="风险等级")
    message: str = Field(..., description="检查消息")
    current_value: Optional[float] = Field(None, description="当前值")
    threshold: Optional[float] = Field(None, description="阈值")
    details: Optional[Dict[str, Any]] = Field(None, description="详细信息")

class ComprehensiveRiskCheckResponse(BaseModel):
    """综合风险检查响应"""
    check_id: str = Field(..., description="检查ID")
    total_checks: int = Field(..., description="总检查项目数")
    passed_checks: int = Field(..., description="通过的检查项目数")
    failed_checks: int = Field(..., description="失败的检查项目数")
    warning_checks: int = Field(..., description="警告的检查项目数")
    overall_result: str = Field(..., description="总体检查结果")
    check_results: List[RiskCheckResponse] = Field(..., description="详细检查结果")

# ==================== 全局服务实例 ====================

_risk_service = None

async def get_risk_service() -> PreTradeRiskService:
    """获取风险服务实例"""
    global _risk_service
    if _risk_service is None:
        if PreTradeRiskService is None:
            raise HTTPException(status_code=503, detail="Risk service not available")
        _risk_service = PreTradeRiskService({})
        await _risk_service.initialize()
    return _risk_service

# ==================== API端点实现 ====================

@router.post("/pre-trade-check", response_model=ComprehensiveRiskCheckResponse, summary="事前风险检查", tags=["风险控制"])
async def pre_trade_risk_check(
    request: OrderRiskCheckRequest,
    current_user: Dict[str, Any] = Depends(None)  # 暂时移除认证依赖以便测试
) -> ComprehensiveRiskCheckResponse:
    """
    事前交易风险检查
    
    对订单进行全面的风险检查，包括：
    - 持仓限额检查
    - 资金充足性检查  
    - 集中度风险检查
    - 流动性风险检查
    - 杠杆率检查
    - 行业配置检查
    - 风险预算检查
    """
    try:
        import uuid
        check_id = str(uuid.uuid4())
        
        service = await get_risk_service()
        
        # 构建订单数据
        order_data = {
            'symbol': request.symbol,
            'quantity': request.quantity,
            'price': request.price,
            'side': request.side,
            'portfolio_id': request.portfolio_id or 'default_portfolio'
        }
        
        # 执行综合风险检查
        check_results = await service.comprehensive_check(order_data, check_id)
        
        # 统计检查结果
        passed_checks = sum(1 for r in check_results if r.status.value == 'PASSED')
        failed_checks = sum(1 for r in check_results if r.status.value == 'FAILED')
        warning_checks = sum(1 for r in check_results if r.status.value == 'WARNING')
        blocked_checks = sum(1 for r in check_results if r.status.value == 'BLOCKED')
        
        # 确定总体结果
        if failed_checks > 0 or blocked_checks > 0:
            overall_result = "REJECTED"
        elif warning_checks > 0:
            overall_result = "APPROVED_WITH_WARNING"
        else:
            overall_result = "APPROVED"
        
        # 转换检查结果
        response_results = []
        for result in check_results:
            response_results.append(RiskCheckResponse(
                check_type=result.check_type,
                status=result.status.value,
                risk_level=result.risk_level.value,
                message=result.message,
                current_value=result.current_value,
                threshold=result.threshold,
                details=result.details
            ))
        
        return ComprehensiveRiskCheckResponse(
            check_id=check_id,
            total_checks=len(check_results),
            passed_checks=passed_checks,
            failed_checks=failed_checks,
            warning_checks=warning_checks,
            overall_result=overall_result,
            check_results=response_results
        )
        
    except Exception as e:
        logger.error(f"Pre-trade risk check failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/position-limits", response_model=Dict[str, Any], summary="获取持仓限额", tags=["风险配置"])
async def get_position_limits(
    symbol: Optional[str] = None,
    current_user: Dict[str, Any] = Depends(None)
) -> Dict[str, Any]:
    """获取持仓限额配置"""
    try:
        service = await get_risk_service()
        
        if symbol:
            # 获取特定股票的持仓限额
            limit = await service._get_position_limit(symbol)
            if limit:
                return {
                    'symbol': limit.symbol,
                    'max_position_shares': float(limit.max_position_shares),
                    'max_position_value': float(limit.max_position_value),
                    'max_position_pct': float(limit.max_position_pct),
                    'soft_limit': float(limit.soft_limit) if limit.soft_limit else None
                }
            else:
                raise HTTPException(status_code=404, detail="Position limit not found")
        else:
            # 获取所有持仓限额配置
            return {
                'message': 'Position limits configuration',
                'default_limits': {
                    'max_position_shares': 100000,
                    'max_position_value': 1000000,
                    'max_position_pct': 0.10,
                    'soft_limit': 800000
                }
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get position limits: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/capital-limits/{portfolio_id}", response_model=Dict[str, Any], summary="获取资金限额", tags=["风险配置"])
async def get_capital_limits(
    portfolio_id: str,
    current_user: Dict[str, Any] = Depends(None)
) -> Dict[str, Any]:
    """获取组合资金限额"""
    try:
        service = await get_risk_service()
        limit = await service._get_capital_limit(portfolio_id)
        
        if limit:
            return {
                'portfolio_id': limit.portfolio_id,
                'total_capital': float(limit.total_capital),
                'available_capital': float(limit.available_capital),
                'used_capital': float(limit.used_capital),
                'intraday_limit': float(limit.intraday_limit),
                'intraday_used': float(limit.intraday_used),
                'capital_utilization_rate': limit.capital_utilization_rate
            }
        else:
            raise HTTPException(status_code=404, detail="Capital limit not found")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get capital limits: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/health", summary="风险服务健康检查", tags=["系统"])
async def risk_service_health():
    """风险服务健康检查"""
    try:
        service = await get_risk_service()
        return {
            'status': 'healthy',
            'service': 'risk_management',
            'version': '1.0.0',
            'timestamp': datetime.now().isoformat(),
            'checks_available': [
                'position_limit',
                'capital_limit', 
                'concentration_limit',
                'liquidity_risk',
                'leverage_limit',
                'sector_limit',
                'risk_budget'
            ]
        }
    except Exception as e:
        logger.error(f"Risk service health check failed: {e}")
        raise HTTPException(status_code=503, detail=f"Service unavailable: {str(e)}")

# ================ VaR/CVaR风险计算接口 ================

@router.post("/var/calculate", summary="计算组合VaR", tags=["风险测量"])
async def calculate_portfolio_var(
    portfolio_id: str,
    var_request: VaRRequest,
    current_user: Dict = Depends(lambda: {"user_id": "demo_user"})  # 临时依赖
):
    """
    计算组合VaR
    
    参数:
    - portfolio_id: 组合ID
    - var_request: VaR计算请求参数
    
    返回:
    - VaR计算结果
    """
    try:
        logger.info(f"用户 {current_user.get('user_id')} 请求计算组合 {portfolio_id} 的VaR")
        
        if not risk_management_service:
            return {
                "error": "风险管理服务暂未可用",
                "message": "Risk management service is not available",
                "status": "service_unavailable"
            }
        
        result = await risk_management_service.calculate_portfolio_var(
            portfolio_id, var_request
        )
        
        if result.success:
            return {
                "success": True,
                "data": result.data,
                "timestamp": datetime.now().isoformat()
            }
        else:
            raise HTTPException(status_code=400, detail=result.error)
            
    except Exception as e:
        logger.error(f"VaR计算失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"VaR计算失败: {str(e)}")


@router.post("/var/batch", summary="批量VaR计算", tags=["风险测量"])
async def batch_calculate_var(
    portfolio_ids: List[str],
    confidence_levels: List[float] = [0.95, 0.99],
    current_user: Dict = Depends(lambda: {"user_id": "demo_user"})
):
    """
    批量计算多个组合的VaR
    
    参数:
    - portfolio_ids: 组合ID列表
    - confidence_levels: 置信水平列表
    
    返回:
    - 批量VaR计算结果
    """
    try:
        logger.info(f"用户 {current_user.get('user_id')} 请求批量计算VaR，组合数量: {len(portfolio_ids)}")
        
        if not risk_management_service:
            return {
                "error": "风险管理服务暂未可用",
                "portfolios_count": len(portfolio_ids),
                "status": "service_unavailable"
            }
        
        result = await risk_management_service.batch_calculate_var(
            portfolio_ids, confidence_levels
        )
        
        if result.success:
            return {
                "success": True,
                "data": result.data,
                "timestamp": datetime.now().isoformat()
            }
        else:
            raise HTTPException(status_code=400, detail=result.error)
            
    except Exception as e:
        logger.error(f"批量VaR计算失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"批量VaR计算失败: {str(e)}")


# ================ 压力测试接口 ================

@router.post("/stress-test/run", summary="执行压力测试", tags=["压力测试"])
async def run_stress_test(
    stress_request: StressTestRequest,
    current_user: Dict = Depends(lambda: {"user_id": "demo_user"})
):
    """
    执行压力测试
    
    参数:
    - stress_request: 压力测试请求参数
    
    返回:
    - 压力测试结果
    """
    try:
        logger.info(f"用户 {current_user.get('user_id')} 请求执行压力测试")
        
        if not risk_management_service:
            return {
                "error": "风险管理服务暂未可用",
                "message": "Stress test service is not available",
                "status": "service_unavailable"
            }
        
        result = await risk_management_service.run_stress_test(stress_request)
        
        if result.success:
            return {
                "success": True,
                "data": result.data,
                "timestamp": datetime.now().isoformat()
            }
        else:
            raise HTTPException(status_code=400, detail=result.error)
            
    except Exception as e:
        logger.error(f"压力测试失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"压力测试失败: {str(e)}")


@router.get("/stress-test/scenarios", summary="获取可用压力测试场景", tags=["压力测试"])
async def get_stress_scenarios():
    """
    获取可用的压力测试场景列表
    
    返回:
    - 压力测试场景列表
    """
    try:
        scenarios = [
            {
                "name": "2008金融危机",
                "description": "次贷危机引发的全球金融危机",
                "severity": "extreme"
            },
            {
                "name": "2015股灾",
                "description": "中国A股市场异常波动",
                "severity": "high"
            },
            {
                "name": "2020疫情冲击",
                "description": "新冠疫情引发的市场恐慌",
                "severity": "high"
            },
            {
                "name": "2018贸易战",
                "description": "中美贸易摩擦影响",
                "severity": "medium"
            },
            {
                "name": "2022俄乌冲突",
                "description": "地缘政治冲击",
                "severity": "medium"
            }
        ]
        
        return {
            "success": True,
            "scenarios": scenarios,
            "total_count": len(scenarios),
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"获取压力测试场景失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取压力测试场景失败: {str(e)}")


# ================ 风险归因分析接口 ================

@router.post("/attribution/analyze", summary="风险归因分析", tags=["风险归因"])
async def analyze_risk_attribution(
    portfolio_id: str,
    attribution_type: str = "comprehensive",
    current_user: Dict = Depends(lambda: {"user_id": "demo_user"})
):
    """
    风险归因分析
    
    参数:
    - portfolio_id: 组合ID
    - attribution_type: 归因类型 (factor/sector/pca/comprehensive)
    
    返回:
    - 风险归因分析结果
    """
    try:
        logger.info(f"用户 {current_user.get('user_id')} 请求风险归因分析: {portfolio_id}")
        
        if not risk_management_service:
            return {
                "error": "风险管理服务暂未可用",
                "portfolio_id": portfolio_id,
                "attribution_type": attribution_type,
                "status": "service_unavailable"
            }
        
        result = await risk_management_service.analyze_risk_attribution(
            portfolio_id, attribution_type
        )
        
        if result.success:
            return {
                "success": True,
                "data": result.data,
                "timestamp": datetime.now().isoformat()
            }
        else:
            raise HTTPException(status_code=400, detail=result.error)
            
    except Exception as e:
        logger.error(f"风险归因分析失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"风险归因分析失败: {str(e)}")


# ================ 实时风险监控接口 ================

@router.post("/monitoring/start", summary="启动风险监控", tags=["风险监控"])
async def start_risk_monitoring(
    background_tasks: BackgroundTasks,
    current_user: Dict = Depends(lambda: {"user_id": "demo_user"})
):
    """
    启动实时风险监控
    
    返回:
    - 监控启动状态
    """
    try:
        logger.info(f"用户 {current_user.get('user_id')} 请求启动风险监控")
        
        if not risk_management_service:
            return {
                "error": "风险管理服务暂未可用",
                "message": "Risk monitoring service is not available",
                "status": "service_unavailable"
            }
        
        result = await risk_management_service.start_risk_monitoring()
        
        if result.success:
            return {
                "success": True,
                "message": "风险监控已启动",
                "data": result.data,
                "timestamp": datetime.now().isoformat()
            }
        else:
            raise HTTPException(status_code=400, detail=result.error)
            
    except Exception as e:
        logger.error(f"启动风险监控失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"启动风险监控失败: {str(e)}")


@router.post("/monitoring/stop", summary="停止风险监控", tags=["风险监控"])
async def stop_risk_monitoring(
    current_user: Dict = Depends(lambda: {"user_id": "demo_user"})
):
    """
    停止实时风险监控
    
    返回:
    - 监控停止状态
    """
    try:
        logger.info(f"用户 {current_user.get('user_id')} 请求停止风险监控")
        
        if not risk_management_service:
            return {
                "error": "风险管理服务暂未可用",
                "message": "Risk monitoring service is not available",
                "status": "service_unavailable"
            }
        
        result = await risk_management_service.stop_risk_monitoring()
        
        if result.success:
            return {
                "success": True,
                "message": "风险监控已停止",
                "data": result.data,
                "timestamp": datetime.now().isoformat()
            }
        else:
            raise HTTPException(status_code=400, detail=result.error)
            
    except Exception as e:
        logger.error(f"停止风险监控失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"停止风险监控失败: {str(e)}")


# ================ 风险报告接口 ================

@router.get("/reports/{portfolio_id}", summary="获取风险报告", tags=["风险报告"])
async def get_risk_report(
    portfolio_id: str,
    report_date: Optional[str] = None,
    current_user: Dict = Depends(lambda: {"user_id": "demo_user"})
):
    """
    获取综合风险报告
    
    参数:
    - portfolio_id: 组合ID
    - report_date: 报告日期 (可选，默认为当前日期)
    
    返回:
    - 综合风险报告
    """
    try:
        logger.info(f"用户 {current_user.get('user_id')} 请求风险报告: {portfolio_id}")
        
        if not risk_management_service:
            return {
                "error": "风险管理服务暂未可用",
                "portfolio_id": portfolio_id,
                "status": "service_unavailable"
            }
        
        report_date_obj = None
        if report_date:
            try:
                report_date_obj = datetime.fromisoformat(report_date)
            except ValueError:
                raise HTTPException(status_code=400, detail="无效的日期格式，请使用ISO格式")
        
        result = await risk_management_service.get_risk_report(
            portfolio_id, report_date_obj
        )
        
        if result.success:
            return {
                "success": True,
                "data": result.data,
                "timestamp": datetime.now().isoformat()
            }
        else:
            raise HTTPException(status_code=400, detail=result.error)
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取风险报告失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取风险报告失败: {str(e)}")


# ================ 健康检查和状态接口 ================

@router.get("/health", summary="风险管理服务健康检查", tags=["健康检查"])
async def health_check():
    """
    风险管理服务健康检查
    
    返回:
    - 服务健康状态
    """
    try:
        if not risk_management_service:
            return {
                "status": "unavailable",
                "message": "Risk management service is not available",
                "service_name": "risk_management",
                "timestamp": datetime.now().isoformat()
            }
        
        # 简单的服务可用性检查
        return {
            "status": "healthy",
            "message": "Risk management service is running",
            "service_name": "risk_management",
            "version": "1.0.0",
            "features": [
                "VaR/CVaR计算",
                "压力测试",
                "风险归因分析",
                "实时监控",
                "风险报告"
            ],
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"健康检查失败: {str(e)}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "service_name": "risk_management",
            "timestamp": datetime.now().isoformat()
        }


# ================ 错误处理中间件 ================

@router.middleware("http")
async def risk_api_middleware(request, call_next):
    """风险管理API专用中间件"""
    start_time = datetime.now()
    
    try:
        response = await call_next(request)
        
        # 记录API调用日志
        duration = (datetime.now() - start_time).total_seconds()
        logger.info(f"Risk API调用 - 路径: {request.url.path}, 耗时: {duration:.3f}s")
        
        return response
        
    except Exception as e:
        logger.error(f"Risk API调用异常 - 路径: {request.url.path}, 错误: {str(e)}")
        raise