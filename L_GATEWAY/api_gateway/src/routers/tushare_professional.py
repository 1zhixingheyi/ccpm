"""
Tushare专业数据API路由

Phase 3实施：基于用户Tushare 2000积分优势，提供专业级金融数据API服务。
实现机构评级、股票回购、限售股解禁、期权信息等4个专业独占接口。

Author: Phase 3网关层团队
Created: 2025-08-31
"""

from typing import Dict, List, Optional, Any
from datetime import datetime, date
from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel, Field

# 导入服务层
from L_SERVICE.market_data_service.services.tushare_professional_service import tushare_professional_service

# 创建路由器
router = APIRouter(prefix="/tushare/professional", tags=["Tushare专业数据接口"])


# ==================== 响应模型定义 ====================

class TushareProfessionalHealthResponse(BaseModel):
    """Tushare专业服务健康状态响应"""
    service: str
    status: str
    timestamp: datetime
    client_status: str
    token_configured: bool
    api_test: Optional[str] = None


class InvestmentAnalysisResponse(BaseModel):
    """投资分析响应模型"""
    symbol: str
    analysis_date: datetime
    analysis_type: str
    enhanced_investment_recommendation: Dict[str, Any]
    institutional_ratings: Optional[Dict[str, Any]] = None
    stock_repurchases: Optional[Dict[str, Any]] = None
    share_float_schedule: Optional[Dict[str, Any]] = None
    data_completeness: float


class InstitutionalRatingsResponse(BaseModel):
    """机构评级响应模型"""
    symbol: str
    query_period: str
    ratings: List[Dict[str, Any]]
    total_count: int
    avg_target_price: float
    rating_distribution: Dict[str, int]
    data_source: str
    api_interface: str
    timestamp: datetime


class ComprehensiveAnalysisResponse(BaseModel):
    """综合分析响应模型"""
    symbol: str
    report_date: datetime
    report_type: str
    analysis_modules: List[str]
    comprehensive_rating: Optional[Dict[str, Any]] = None
    report_completeness: float
    investment_analysis: Optional[Dict[str, Any]] = None
    equity_structure_analysis: Optional[Dict[str, Any]] = None
    institutional_ratings_analysis: Optional[Dict[str, Any]] = None


# ==================== API端点实现 ====================

@router.get("/health", response_model=TushareProfessionalHealthResponse)
async def get_tushare_professional_health():
    """获取Tushare专业服务健康状态"""
    try:
        health_data = await tushare_professional_service.health_check()
        return TushareProfessionalHealthResponse(**health_data)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"健康检查失败: {str(e)}")


# ==================== 投资决策支持API ====================

@router.get("/analysis/investment/{symbol}", response_model=Dict[str, Any])
async def get_investment_analysis(symbol: str):
    """获取投资分析报告
    
    基于2000积分专业数据，生成综合投资决策支持报告
    """
    try:
        # 确保服务初始化
        if not tushare_professional_service.is_healthy:
            await tushare_professional_service.initialize()
        
        result = await tushare_professional_service.get_investment_analysis(symbol)
        if result.success:
            return {"success": True, "data": result.data, "message": result.message}
        else:
            raise HTTPException(status_code=400, detail=result.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"投资分析失败: {str(e)}")


@router.get("/ratings/{symbol}", response_model=Dict[str, Any])
async def get_institutional_ratings(
    symbol: str,
    days_back: int = Query(30, description="回顾天数", ge=1, le=365)
):
    """获取机构评级数据 (stk_surv)
    
    2000积分专享：券商研报评级、目标价等投资决策数据
    """
    try:
        if not tushare_professional_service.is_healthy:
            await tushare_professional_service.initialize()
        
        result = await tushare_professional_service.get_institutional_ratings_analysis(symbol, days_back)
        if result.success:
            return {"success": True, "data": result.data, "message": result.message}
        else:
            raise HTTPException(status_code=400, detail=result.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"机构评级获取失败: {str(e)}")


@router.get("/repurchases/{symbol}")
async def get_stock_repurchases(symbol: str):
    """获取股票回购数据 (repurchase)
    
    2000积分专享：回购方案、实施进度、金额规模
    """
    try:
        if not tushare_professional_service.is_healthy:
            await tushare_professional_service.initialize()
        
        result = await tushare_professional_service.professional_client.get_stock_repurchases(symbol)
        if result.success:
            return {"success": True, "data": result.data, "message": result.message}
        else:
            raise HTTPException(status_code=400, detail=result.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"股票回购数据获取失败: {str(e)}")


@router.get("/repurchases/market")
async def get_market_repurchases(
    start_date: Optional[str] = Query(None, description="开始日期 YYYYMMDD"),
    end_date: Optional[str] = Query(None, description="结束日期 YYYYMMDD")
):
    """获取全市场回购数据
    
    2000积分专享：市场回购统计和分析
    """
    try:
        if not tushare_professional_service.is_healthy:
            await tushare_professional_service.initialize()
        
        result = await tushare_professional_service.professional_client.get_stock_repurchases(
            symbol=None, start_date=start_date, end_date=end_date
        )
        if result.success:
            return {"success": True, "data": result.data, "message": result.message}
        else:
            raise HTTPException(status_code=400, detail=result.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"市场回购数据获取失败: {str(e)}")


# ==================== 股权结构分析API ====================

@router.get("/analysis/equity/{symbol}")
async def get_equity_structure_analysis(symbol: str):
    """获取股权结构分析
    
    基于回购和解禁数据，分析股权结构变化和稳定性
    """
    try:
        if not tushare_professional_service.is_healthy:
            await tushare_professional_service.initialize()
        
        result = await tushare_professional_service.get_equity_structure_analysis(symbol)
        if result.success:
            return {"success": True, "data": result.data, "message": result.message}
        else:
            raise HTTPException(status_code=400, detail=result.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"股权结构分析失败: {str(e)}")


@router.get("/float-schedule/{symbol}")
async def get_share_float_schedule(
    symbol: str,
    start_date: Optional[str] = Query(None, description="开始日期 YYYYMMDD"),
    end_date: Optional[str] = Query(None, description="结束日期 YYYYMMDD")
):
    """获取限售股解禁时间表 (share_float)
    
    2000积分专享：解禁时间、规模、对股价影响分析
    """
    try:
        if not tushare_professional_service.is_healthy:
            await tushare_professional_service.initialize()
        
        result = await tushare_professional_service.professional_client.get_share_float_schedule(
            symbol, start_date, end_date
        )
        if result.success:
            return {"success": True, "data": result.data, "message": result.message}
        else:
            raise HTTPException(status_code=400, detail=result.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"解禁时间表获取失败: {str(e)}")


@router.get("/float-schedule/market")
async def get_market_float_schedule(
    start_date: Optional[str] = Query(None, description="开始日期 YYYYMMDD"),
    end_date: Optional[str] = Query(None, description="结束日期 YYYYMMDD")
):
    """获取全市场解禁时间表
    
    2000积分专享：市场整体解禁压力分析
    """
    try:
        if not tushare_professional_service.is_healthy:
            await tushare_professional_service.initialize()
        
        result = await tushare_professional_service.professional_client.get_share_float_schedule(
            symbol=None, start_date=start_date, end_date=end_date
        )
        if result.success:
            return {"success": True, "data": result.data, "message": result.message}
        else:
            raise HTTPException(status_code=400, detail=result.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"市场解禁时间表获取失败: {str(e)}")


# ==================== 期权市场API ====================

@router.get("/options/basic")
async def get_options_basic_info(
    exchange: str = Query("SSE", description="交易所代码"),
    option_type: Optional[str] = Query(None, description="期权类型 C-看涨 P-看跌")
):
    """获取期权基本信息 (opt_basic)
    
    2000积分专享：期权合约信息、到期时间、行权价格
    """
    try:
        if not tushare_professional_service.is_healthy:
            await tushare_professional_service.initialize()
        
        result = await tushare_professional_service.professional_client.get_options_basic_info(
            exchange, option_type
        )
        if result.success:
            return {"success": True, "data": result.data, "message": result.message}
        else:
            raise HTTPException(status_code=400, detail=result.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"期权基本信息获取失败: {str(e)}")


@router.get("/analysis/options")
async def get_options_market_analysis(
    exchange: str = Query("SSE", description="交易所代码")
):
    """获取期权市场分析
    
    基于期权数据的市场结构和交易机会分析
    """
    try:
        if not tushare_professional_service.is_healthy:
            await tushare_professional_service.initialize()
        
        result = await tushare_professional_service.get_options_market_analysis(exchange)
        if result.success:
            return {"success": True, "data": result.data, "message": result.message}
        else:
            raise HTTPException(status_code=400, detail=result.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"期权市场分析失败: {str(e)}")


# ==================== 综合分析API ====================

@router.get("/analysis/comprehensive/{symbol}", response_model=Dict[str, Any])
async def get_comprehensive_professional_analysis(
    symbol: str,
    include_options: bool = Query(False, description="是否包含期权分析")
):
    """获取综合专业分析报告
    
    整合所有2000积分专业数据，生成全面投资分析报告
    """
    try:
        if not tushare_professional_service.is_healthy:
            await tushare_professional_service.initialize()
        
        result = await tushare_professional_service.get_comprehensive_professional_analysis(
            symbol, include_options
        )
        if result.success:
            return {"success": True, "data": result.data, "message": result.message}
        else:
            raise HTTPException(status_code=400, detail=result.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"综合专业分析失败: {str(e)}")


# ==================== 批量分析API ====================

@router.post("/analysis/batch")
async def get_batch_professional_analysis(
    symbols: List[str] = Query(..., description="股票代码列表"),
    analysis_types: List[str] = Query(..., description="分析类型列表")
):
    """批量获取专业分析数据
    
    支持的分析类型：
    - investment: 投资分析
    - ratings: 机构评级分析
    - equity: 股权结构分析
    - comprehensive: 综合分析
    """
    try:
        if not tushare_professional_service.is_healthy:
            await tushare_professional_service.initialize()
        
        if len(symbols) > 20:
            raise HTTPException(status_code=400, detail="批量分析最多支持20个股票")
        
        batch_results = {}
        
        for symbol in symbols:
            symbol_results = {}
            
            for analysis_type in analysis_types:
                try:
                    if analysis_type == "investment":
                        result = await tushare_professional_service.get_investment_analysis(symbol)
                    elif analysis_type == "ratings":
                        result = await tushare_professional_service.get_institutional_ratings_analysis(symbol)
                    elif analysis_type == "equity":
                        result = await tushare_professional_service.get_equity_structure_analysis(symbol)
                    elif analysis_type == "comprehensive":
                        result = await tushare_professional_service.get_comprehensive_professional_analysis(symbol)
                    else:
                        symbol_results[analysis_type] = {
                            "success": False,
                            "error": f"不支持的分析类型: {analysis_type}"
                        }
                        continue
                    
                    symbol_results[analysis_type] = {
                        "success": result.success,
                        "data": result.data if result.success else None,
                        "message": result.message
                    }
                    
                except Exception as e:
                    symbol_results[analysis_type] = {
                        "success": False,
                        "error": str(e)
                    }
            
            batch_results[symbol] = symbol_results
        
        return {
            "success": True,
            "data": batch_results,
            "message": f"批量分析完成，处理了{len(symbols)}个股票"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"批量分析失败: {str(e)}")


# ==================== 服务统计API ====================

@router.get("/stats")
async def get_professional_service_statistics():
    """获取Tushare专业服务统计信息"""
    try:
        stats = await tushare_professional_service.get_service_statistics()
        return {"success": True, "data": stats, "message": "专业服务统计信息"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取服务统计失败: {str(e)}")


# ==================== 数据质量API ====================

@router.get("/quality/check/{symbol}")
async def check_data_quality(symbol: str):
    """检查指定股票的专业数据质量和覆盖度"""
    try:
        if not tushare_professional_service.is_healthy:
            await tushare_professional_service.initialize()
        
        # 检查各个数据源的可用性
        quality_check = {
            'symbol': symbol,
            'check_time': datetime.now(),
            'data_availability': {}
        }
        
        # 测试机构评级数据
        ratings_result = await tushare_professional_service.professional_client.get_institutional_ratings(symbol)
        quality_check['data_availability']['institutional_ratings'] = {
            'available': ratings_result.success,
            'record_count': ratings_result.data.get('total_count', 0) if ratings_result.success else 0
        }
        
        # 测试回购数据
        repurchase_result = await tushare_professional_service.professional_client.get_stock_repurchases(symbol)
        quality_check['data_availability']['stock_repurchases'] = {
            'available': repurchase_result.success,
            'record_count': repurchase_result.data.get('total_count', 0) if repurchase_result.success else 0
        }
        
        # 测试解禁数据
        float_result = await tushare_professional_service.professional_client.get_share_float_schedule(symbol)
        quality_check['data_availability']['share_float'] = {
            'available': float_result.success,
            'record_count': float_result.data.get('total_count', 0) if float_result.success else 0
        }
        
        # 计算数据质量评分
        available_sources = sum([1 for source in quality_check['data_availability'].values() if source['available']])
        quality_score = (available_sources / 3) * 100
        
        quality_check['quality_summary'] = {
            'overall_score': quality_score,
            'available_sources': available_sources,
            'total_sources': 3,
            'quality_grade': 'A' if quality_score > 80 else 'B' if quality_score > 60 else 'C'
        }
        
        return {
            "success": True,
            "data": quality_check,
            "message": f"{symbol}数据质量检查完成，评分{quality_score:.1f}/100"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"数据质量检查失败: {str(e)}")


# ==================== 快捷API ====================

@router.get("/quick/rating-summary/{symbol}")
async def get_quick_rating_summary(symbol: str):
    """快速获取评级摘要"""
    try:
        if not tushare_professional_service.is_healthy:
            await tushare_professional_service.initialize()
        
        result = await tushare_professional_service.professional_client.get_institutional_ratings(symbol)
        if result.success:
            data = result.data
            summary = {
                'symbol': symbol,
                'total_ratings': data.get('total_count', 0),
                'avg_target_price': data.get('avg_target_price', 0),
                'dominant_rating': max(data.get('rating_distribution', {}).items(), 
                                     key=lambda x: x[1])[0] if data.get('rating_distribution') else 'N/A'
            }
            return {"success": True, "data": summary, "message": "评级摘要"}
        else:
            raise HTTPException(status_code=400, detail=result.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"快速评级摘要失败: {str(e)}")


@router.get("/quick/investment-score/{symbol}")
async def get_quick_investment_score(symbol: str):
    """快速获取投资评分"""
    try:
        if not tushare_professional_service.is_healthy:
            await tushare_professional_service.initialize()
        
        result = await tushare_professional_service.get_investment_analysis(symbol)
        if result.success:
            score_info = result.data.get('enhanced_investment_recommendation', {})
            summary = {
                'symbol': symbol,
                'investment_score': score_info.get('overall_score', 50),
                'rating_grade': result.data.get('comprehensive_rating', {}).get('rating_grade', 'C'),
                'recommendation': score_info.get('position_suggestion', 'hold')
            }
            return {"success": True, "data": summary, "message": "投资评分"}
        else:
            raise HTTPException(status_code=400, detail=result.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"快速投资评分失败: {str(e)}")


# 导入asyncio用于批量API
import asyncio