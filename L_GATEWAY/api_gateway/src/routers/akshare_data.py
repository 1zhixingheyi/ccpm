"""
AKShare数据API路由

提供AKShare数据服务的REST API接口，作为五层架构中网关层的AKShare数据端点。
实现标准化的API设计，提供完整的AKShare数据访问能力。

Author: API网关团队
Created: 2025-08-31
"""

from typing import Dict, List, Optional, Any
from datetime import datetime, date
from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel, Field

# 导入服务层
from L_SERVICE.market_data_service.services.akshare_service import akshare_service

# 创建路由器
router = APIRouter(prefix="/akshare", tags=["AKShare数据接口"])


# ==================== 响应模型定义 ====================

class AKShareHealthResponse(BaseModel):
    """AKShare服务健康状态响应"""
    service: str
    status: str
    timestamp: datetime
    adapters: Dict[str, str]
    last_check: datetime


class MarketOverviewResponse(BaseModel):
    """市场概况响应模型"""
    date: date
    timestamp: datetime
    data_source: str
    overall_rating: float
    market_grade: str
    trading_suggestion: str
    data_completeness: float
    analysis_quality: str
    limit_analysis: Optional[Dict[str, Any]] = None
    sentiment_analysis: Optional[Dict[str, Any]] = None
    technical_analysis: Optional[Dict[str, Any]] = None
    market_breadth: Optional[Dict[str, Any]] = None


class SentimentAnalysisResponse(BaseModel):
    """情绪分析响应模型"""
    analysis_date: date
    timestamp: datetime
    overall_sentiment_score: float
    sentiment_level: str
    component_count: int
    data_quality: str
    limit_sentiment: Optional[Dict[str, str]] = None
    concept_sentiment: Optional[Dict[str, Any]] = None
    news_sentiment: Optional[Dict[str, Any]] = None
    fund_sentiment: Optional[Dict[str, Any]] = None


class TechnicalAnalysisResponse(BaseModel):
    """技术分析响应模型"""
    timestamp: datetime
    analysis_components: List[str]
    market_breadth: Optional[Dict[str, Any]] = None
    sentiment: Optional[Dict[str, Any]] = None
    sector_rotation: Optional[Dict[str, Any]] = None
    comprehensive: Optional[Dict[str, Any]] = None


# ==================== API端点实现 ====================

@router.get("/health", response_model=AKShareHealthResponse)
async def get_akshare_health():
    """获取AKShare服务健康状态"""
    try:
        health_data = await akshare_service.health_check()
        return AKShareHealthResponse(**health_data)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"健康检查失败: {str(e)}")


@router.get("/stocks/list")
async def get_stock_list(
    market: str = Query("A", description="市场类型，A股、港股等")
):
    """获取股票列表"""
    try:
        result = await akshare_service.get_stock_list(market)
        if result.success:
            return {"success": True, "data": result.data, "message": result.message}
        else:
            raise HTTPException(status_code=400, detail=result.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取股票列表失败: {str(e)}")


@router.get("/stocks/{symbol}/info")
async def get_stock_info(symbol: str):
    """获取股票基本信息"""
    try:
        result = await akshare_service.get_stock_info(symbol)
        if result.success:
            return {"success": True, "data": result.data, "message": result.message}
        else:
            raise HTTPException(status_code=400, detail=result.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取股票信息失败: {str(e)}")


@router.get("/stocks/{symbol}/kline")
async def get_stock_kline(
    symbol: str,
    period: str = Query("daily", description="K线周期"),
    start_date: Optional[str] = Query(None, description="开始日期 YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="结束日期 YYYY-MM-DD")
):
    """获取股票K线数据"""
    try:
        result = await akshare_service.get_stock_kline(symbol, period, start_date, end_date)
        if result.success:
            return {"success": True, "data": result.data, "message": result.message}
        else:
            raise HTTPException(status_code=400, detail=result.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取K线数据失败: {str(e)}")


# ==================== 市场情绪API ====================

@router.get("/sentiment/limit-analysis")
async def get_limit_stocks_analysis(
    trade_date: Optional[str] = Query(None, description="交易日期 YYYY-MM-DD")
):
    """获取涨停跌停股票分析"""
    try:
        parsed_date = None
        if trade_date:
            parsed_date = datetime.strptime(trade_date, "%Y-%m-%d").date()
        
        result = await akshare_service.get_limit_stocks_analysis(parsed_date)
        if result.success:
            return {"success": True, "data": result.data, "message": result.message}
        else:
            raise HTTPException(status_code=400, detail=result.message)
    except ValueError:
        raise HTTPException(status_code=400, detail="日期格式错误，请使用 YYYY-MM-DD")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取涨停跌停分析失败: {str(e)}")


@router.get("/sentiment/concept-analysis")
async def get_concept_analysis():
    """获取概念板块分析"""
    try:
        result = await akshare_service.get_concept_analysis()
        if result.success:
            return {"success": True, "data": result.data, "message": result.message}
        else:
            raise HTTPException(status_code=400, detail=result.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取概念分析失败: {str(e)}")


@router.get("/sentiment/news-analysis")
async def get_news_sentiment(
    days_back: int = Query(1, description="回顾天数", ge=1, le=30)
):
    """获取新闻情绪分析"""
    try:
        result = await akshare_service.get_market_news_sentiment(days_back)
        if result.success:
            return {"success": True, "data": result.data, "message": result.message}
        else:
            raise HTTPException(status_code=400, detail=result.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取新闻情绪分析失败: {str(e)}")


@router.get("/sentiment/fund-flow")
async def get_fund_flow_analysis():
    """获取资金流向分析"""
    try:
        result = await akshare_service.get_fund_flow_analysis()
        if result.success:
            return {"success": True, "data": result.data, "message": result.message}
        else:
            raise HTTPException(status_code=400, detail=result.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取资金流向分析失败: {str(e)}")


@router.get("/fund-flow/{symbol}")
async def get_individual_fund_flow(
    symbol: str,
    period: str = Query("daily", description="数据周期: daily/realtime")
):
    """获取个股资金流向"""
    try:
        result = await akshare_service.get_individual_fund_flow(symbol, period)
        if result.success:
            return {"success": True, "data": result.data, "message": result.message}
        else:
            raise HTTPException(status_code=400, detail=result.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取个股资金流向失败: {str(e)}")


@router.get("/lhb/detail")
async def get_lhb_detail(
    start_date: str = Query(..., description="开始日期 YYYYMMDD"),
    end_date: str = Query(..., description="结束日期 YYYYMMDD")
):
    """获取龙虎榜详情"""
    try:
        result = await akshare_service.get_lhb_detail(start_date, end_date)
        if result.success:
            return {"success": True, "data": result.data, "message": result.message}
        else:
            raise HTTPException(status_code=400, detail=result.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取龙虎榜详情失败: {str(e)}")


@router.get("/lhb/stock/{symbol}")
async def get_lhb_stock_statistic(symbol: str):
    """获取个股龙虎榜统计"""
    try:
        result = await akshare_service.get_lhb_stock_statistic(symbol)
        if result.success:
            return {"success": True, "data": result.data, "message": result.message}
        else:
            raise HTTPException(status_code=400, detail=result.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取个股龙虎榜统计失败: {str(e)}")


@router.get("/sentiment/comprehensive", response_model=Dict[str, Any])
async def get_comprehensive_sentiment(
    trade_date: Optional[str] = Query(None, description="分析日期 YYYY-MM-DD")
):
    """获取综合市场情绪分析"""
    try:
        parsed_date = None
        if trade_date:
            parsed_date = datetime.strptime(trade_date, "%Y-%m-%d").date()
        
        result = await akshare_service.get_comprehensive_sentiment_analysis(parsed_date)
        if result.success:
            return {"success": True, "data": result.data, "message": result.message}
        else:
            raise HTTPException(status_code=400, detail=result.message)
    except ValueError:
        raise HTTPException(status_code=400, detail="日期格式错误，请使用 YYYY-MM-DD")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"综合情绪分析失败: {str(e)}")


# ==================== 技术指标API ====================

@router.get("/technical/market-breadth")
async def get_market_breadth_indicators(
    trade_date: Optional[str] = Query(None, description="交易日期 YYYY-MM-DD")
):
    """获取市场宽度指标"""
    try:
        parsed_date = None
        if trade_date:
            parsed_date = datetime.strptime(trade_date, "%Y-%m-%d").date()
        
        result = await akshare_service.get_market_breadth(parsed_date)
        if result.success:
            return {"success": True, "data": result.data, "message": result.message}
        else:
            raise HTTPException(status_code=400, detail=result.message)
    except ValueError:
        raise HTTPException(status_code=400, detail="日期格式错误，请使用 YYYY-MM-DD")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取市场宽度指标失败: {str(e)}")


@router.get("/technical/sentiment-indicators")
async def get_sentiment_indicators():
    """获取技术情绪指标"""
    try:
        result = await akshare_service.get_sentiment_indicators()
        if result.success:
            return {"success": True, "data": result.data, "message": result.message}
        else:
            raise HTTPException(status_code=400, detail=result.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取技术情绪指标失败: {str(e)}")


@router.get("/technical/sector-rotation")
async def get_sector_rotation_indicators():
    """获取行业轮动指标"""
    try:
        result = await akshare_service.get_sector_rotation()
        if result.success:
            return {"success": True, "data": result.data, "message": result.message}
        else:
            raise HTTPException(status_code=400, detail=result.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取行业轮动指标失败: {str(e)}")


@router.get("/technical/comprehensive", response_model=Dict[str, Any])
async def get_comprehensive_technical_analysis(
    trade_date: Optional[str] = Query(None, description="分析日期 YYYY-MM-DD")
):
    """获取综合技术分析"""
    try:
        parsed_date = None
        if trade_date:
            parsed_date = datetime.strptime(trade_date, "%Y-%m-%d").date()
        
        result = await akshare_service.get_comprehensive_technical_analysis(parsed_date)
        if result.success:
            return {"success": True, "data": result.data, "message": result.message}
        else:
            raise HTTPException(status_code=400, detail=result.message)
    except ValueError:
        raise HTTPException(status_code=400, detail="日期格式错误，请使用 YYYY-MM-DD")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"综合技术分析失败: {str(e)}")


# ==================== 综合分析API ====================

@router.get("/overview/daily", response_model=Dict[str, Any])
async def get_daily_market_overview(
    trade_date: Optional[str] = Query(None, description="分析日期 YYYY-MM-DD，默认今日")
):
    """获取每日市场综述
    
    整合AKShare所有数据源，提供完整的市场分析概况
    """
    try:
        parsed_date = None
        if trade_date:
            parsed_date = datetime.strptime(trade_date, "%Y-%m-%d").date()
        
        result = await akshare_service.get_daily_market_overview(parsed_date)
        if result.success:
            return {"success": True, "data": result.data, "message": result.message}
        else:
            raise HTTPException(status_code=400, detail=result.message)
    except ValueError:
        raise HTTPException(status_code=400, detail="日期格式错误，请使用 YYYY-MM-DD")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"每日市场综述获取失败: {str(e)}")


@router.get("/stats")
async def get_service_statistics():
    """获取AKShare服务统计信息"""
    try:
        stats = await akshare_service.get_service_statistics()
        return {"success": True, "data": stats, "message": "AKShare服务统计信息"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取服务统计失败: {str(e)}")


# ==================== 批量数据API ====================

@router.post("/batch/analysis")
async def get_batch_analysis(
    analysis_types: List[str] = Query(..., description="分析类型列表"),
    trade_date: Optional[str] = Query(None, description="分析日期 YYYY-MM-DD")
):
    """批量获取多种分析数据
    
    支持的分析类型：
    - limit_analysis: 涨停跌停分析
    - sentiment: 情绪分析
    - technical: 技术分析
    - breadth: 市场宽度
    - overview: 综合概况
    """
    try:
        parsed_date = None
        if trade_date:
            parsed_date = datetime.strptime(trade_date, "%Y-%m-%d").date()
        
        batch_results = {}
        
        # 根据请求的分析类型并行获取数据
        tasks = []
        task_keys = []
        
        for analysis_type in analysis_types:
            if analysis_type == "limit_analysis":
                tasks.append(akshare_service.get_limit_stocks_analysis(parsed_date))
                task_keys.append("limit_analysis")
            elif analysis_type == "sentiment":
                tasks.append(akshare_service.get_comprehensive_sentiment_analysis(parsed_date))
                task_keys.append("sentiment")
            elif analysis_type == "technical":
                tasks.append(akshare_service.get_comprehensive_technical_analysis(parsed_date))
                task_keys.append("technical")
            elif analysis_type == "breadth":
                tasks.append(akshare_service.get_market_breadth(parsed_date))
                task_keys.append("breadth")
            elif analysis_type == "overview":
                tasks.append(akshare_service.get_daily_market_overview(parsed_date))
                task_keys.append("overview")
            else:
                batch_results[analysis_type] = {
                    "success": False,
                    "error": f"不支持的分析类型: {analysis_type}"
                }
        
        # 执行并行任务
        if tasks:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for i, result in enumerate(results):
                key = task_keys[i]
                if isinstance(result, Exception):
                    batch_results[key] = {
                        "success": False,
                        "error": str(result)
                    }
                elif hasattr(result, 'success'):
                    batch_results[key] = {
                        "success": result.success,
                        "data": result.data if result.success else None,
                        "message": result.message
                    }
                else:
                    batch_results[key] = {
                        "success": False,
                        "error": "未知响应格式"
                    }
        
        return {
            "success": True,
            "data": batch_results,
            "message": f"批量分析完成，处理了{len(analysis_types)}种分析类型"
        }
        
    except ValueError:
        raise HTTPException(status_code=400, detail="日期格式错误，请使用 YYYY-MM-DD")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"批量分析失败: {str(e)}")


# ==================== 快捷API ====================

@router.get("/quick/today-overview")
async def get_today_quick_overview():
    """今日快速市场概览"""
    try:
        result = await akshare_service.get_daily_market_overview()
        if result.success:
            # 提取关键信息用于快速概览
            quick_overview = {
                'timestamp': datetime.now(),
                'market_grade': result.data.get('market_grade', 'N/A'),
                'trading_suggestion': result.data.get('trading_suggestion', '中性观望'),
                'overall_rating': result.data.get('overall_rating', 50),
                'data_quality': result.data.get('analysis_quality', 'moderate')
            }
            
            return {"success": True, "data": quick_overview, "message": "今日快速概览"}
        else:
            raise HTTPException(status_code=400, detail=result.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"今日快速概览失败: {str(e)}")


@router.get("/quick/sentiment-score")
async def get_quick_sentiment_score():
    """快速获取市场情绪评分"""
    try:
        result = await akshare_service.get_comprehensive_sentiment_analysis()
        if result.success:
            sentiment_summary = {
                'timestamp': datetime.now(),
                'sentiment_score': result.data.get('overall_sentiment_score', 50),
                'sentiment_level': result.data.get('sentiment_level', 'neutral'),
                'data_quality': result.data.get('data_quality', 'moderate')
            }
            
            return {"success": True, "data": sentiment_summary, "message": "情绪评分获取成功"}
        else:
            raise HTTPException(status_code=400, detail=result.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"情绪评分获取失败: {str(e)}")


# 导入asyncio用于批量API
import asyncio