"""
File Version: v1.0
Created Date: 2025-08-31
Last Modified: 2025-08-31
Author: 多专家决策系统 - 接口设计专家
Purpose: 财务数据服务接口定义
Dependencies: base service interfaces
Status: Implementation

Description:
    财务数据服务标准接口定义，遵循五层架构设计原则，
    提供统一的财务数据访问抽象接口。

Change History:
- v1.0 (2025-08-31): 初始版本，基于多专家决策系统接口设计规范
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any, AsyncIterator
from datetime import date, datetime

from L_SERVICE.base.interfaces.service_interface import IBaseService
from L_SERVICE.financial_data_service.models.financial_models import (
    FinancialDataRequest,
    FinancialDataResponse,
    ComprehensiveFinancialData,
    FinancialMetricsType,
    ReportType
)


class IFinancialDataService(IBaseService):
    """财务数据服务接口
    
    定义财务数据服务的标准能力：
    - 财务指标查询
    - 财务报表获取  
    - 综合财务数据分析
    - 估值指标计算
    - 数据质量保证
    """
    
    # ============ 核心财务数据接口 ============
    
    @abstractmethod
    async def get_financial_indicators(self,
                                     symbol: str,
                                     period: Optional[str] = None,
                                     metrics: Optional[List[str]] = None) -> FinancialDataResponse:
        """获取财务指标数据
        
        Args:
            symbol: 股票代码
            period: 报告期 (YYYYMMDD格式)
            metrics: 指定指标列表
            
        Returns:
            FinancialDataResponse: 财务指标数据响应
        """
        
    @abstractmethod
    async def get_income_statement(self,
                                 symbol: str,
                                 period: Optional[str] = None,
                                 quarters: int = 4) -> FinancialDataResponse:
        """获取利润表数据
        
        Args:
            symbol: 股票代码
            period: 报告期
            quarters: 获取季度数量
            
        Returns:
            FinancialDataResponse: 利润表数据响应
        """
        
    @abstractmethod
    async def get_balance_sheet(self,
                              symbol: str,
                              period: Optional[str] = None,
                              quarters: int = 4) -> FinancialDataResponse:
        """获取资产负债表数据
        
        Args:
            symbol: 股票代码
            period: 报告期
            quarters: 获取季度数量
            
        Returns:
            FinancialDataResponse: 资产负债表数据响应
        """
        
    @abstractmethod
    async def get_cashflow_statement(self,
                                   symbol: str,
                                   period: Optional[str] = None,
                                   quarters: int = 4) -> FinancialDataResponse:
        """获取现金流量表数据
        
        Args:
            symbol: 股票代码
            period: 报告期
            quarters: 获取季度数量
            
        Returns:
            FinancialDataResponse: 现金流量表数据响应
        """
    
    # ============ 综合财务数据接口 ============
    
    @abstractmethod
    async def get_comprehensive_financial_data(self,
                                             symbol: str,
                                             period: Optional[str] = None) -> ComprehensiveFinancialData:
        """获取综合财务数据
        
        并行获取财务指标、利润表、资产负债表、现金流量表等多维度数据
        
        Args:
            symbol: 股票代码
            period: 报告期
            
        Returns:
            ComprehensiveFinancialData: 综合财务数据
        """
        
    @abstractmethod
    async def get_daily_basic_data(self,
                                 symbol: Optional[str] = None,
                                 trade_date: Optional[str] = None) -> FinancialDataResponse:
        """获取每日估值指标
        
        Args:
            symbol: 股票代码 (None则获取全市场)
            trade_date: 交易日期 (YYYYMMDD格式)
            
        Returns:
            FinancialDataResponse: 每日估值数据响应
        """
    
    # ============ 数据分析接口 ============
    
    @abstractmethod
    async def get_financial_trends(self,
                                 symbol: str,
                                 metrics: List[str],
                                 periods: int = 12) -> FinancialDataResponse:
        """获取财务指标趋势分析
        
        Args:
            symbol: 股票代码
            metrics: 分析指标列表
            periods: 分析期数
            
        Returns:
            FinancialDataResponse: 趋势分析数据
        """
        
    @abstractmethod
    async def get_peer_comparison(self,
                                symbol: str,
                                industry: Optional[str] = None,
                                metrics: Optional[List[str]] = None) -> FinancialDataResponse:
        """获取同行对比分析
        
        Args:
            symbol: 股票代码
            industry: 行业分类
            metrics: 对比指标
            
        Returns:
            FinancialDataResponse: 同行对比数据
        """
    
    # ============ 批量处理接口 ============
    
    @abstractmethod
    async def batch_get_financial_data(self,
                                     symbols: List[str],
                                     metrics_type: FinancialMetricsType,
                                     period: Optional[str] = None) -> AsyncIterator[FinancialDataResponse]:
        """批量获取财务数据
        
        Args:
            symbols: 股票代码列表
            metrics_type: 数据类型
            period: 报告期
            
        Yields:
            FinancialDataResponse: 批量财务数据响应
        """
    
    # ============ 数据质量和配额管理接口 ============
    
    @abstractmethod
    async def get_data_quality_metrics(self) -> Dict[str, Any]:
        """获取数据质量指标
        
        Returns:
            Dict[str, Any]: 数据质量统计信息
        """
        
    @abstractmethod
    async def get_quota_status(self) -> Dict[str, Any]:
        """获取配额使用状态
        
        Returns:
            Dict[str, Any]: 配额使用详情 (基于2000积分优势)
        """
        
    @abstractmethod 
    async def get_supported_metrics(self) -> Dict[FinancialMetricsType, List[str]]:
        """获取支持的财务指标列表
        
        Returns:
            Dict[FinancialMetricsType, List[str]]: 按类型分组的指标列表
        """