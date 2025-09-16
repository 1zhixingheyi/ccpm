/**
 * 交易API服务
 * 与Gateway Layer的统一API接口
 */

import { apiClient } from '../http'
import { 
  MarketData, 
  Position, 
  Order, 
  Trade, 
  Strategy, 
  OrderRequest,
  TradingSignal,
  PaginatedResponse,
  ApiResponse 
} from '../../types'

class TradingAPI {
  // ============= 市场数据API =============
  
  /**
   * 获取股票实时行情
   */
  async getMarketData(symbol: string): Promise<MarketData> {
    const response = await apiClient.get<ApiResponse<MarketData>>(`/market/quote/${symbol}`)
    return response.data.data
  }
  
  /**
   * 批量获取股票行情
   */
  async getBatchMarketData(symbols: string[]): Promise<Record<string, MarketData>> {
    const response = await apiClient.post<ApiResponse<Record<string, MarketData>>>(
      '/market/quote/batch',
      { symbols }
    )
    return response.data.data
  }
  
  /**
   * 获取K线数据
   */
  async getKLineData(
    symbol: string, 
    period: string, 
    limit: number = 200
  ): Promise<any[]> {
    const response = await apiClient.get<ApiResponse<any[]>>(
      `/market/kline/${symbol}`,
      { 
        params: { period, limit } 
      }
    )
    return response.data.data
  }
  
  /**
   * 搜索股票
   */
  async searchStocks(keyword: string): Promise<{ symbol: string; name: string }[]> {
    const response = await apiClient.get<ApiResponse<{ symbol: string; name: string }[]>>(
      '/market/search',
      { params: { q: keyword } }
    )
    return response.data.data
  }
  
  // ============= 交易相关API =============
  
  /**
   * 获取账户信息
   */
  async getAccount(): Promise<{
    totalValue: number
    availableCash: number
    frozenCash: number
    marketValue: number
  }> {
    const response = await apiClient.get<ApiResponse<any>>('/trading/account')
    return response.data.data
  }
  
  /**
   * 获取持仓列表
   */
  async getPositions(): Promise<Position[]> {
    const response = await apiClient.get<ApiResponse<Position[]>>('/trading/positions')
    return response.data.data
  }
  
  /**
   * 获取订单列表
   */
  async getOrders(params?: {
    status?: Order['status']
    symbol?: string
    startDate?: string
    endDate?: string
    page?: number
    pageSize?: number
  }): Promise<PaginatedResponse<Order>> {
    const response = await apiClient.get<ApiResponse<PaginatedResponse<Order>>>(
      '/trading/orders',
      { params }
    )
    return response.data.data
  }
  
  /**
   * 获取成交记录
   */
  async getTrades(params?: {
    symbol?: string
    startDate?: string
    endDate?: string
    page?: number
    pageSize?: number
  }): Promise<PaginatedResponse<Trade>> {
    const response = await apiClient.get<ApiResponse<PaginatedResponse<Trade>>>(
      '/trading/trades',
      { params }
    )
    return response.data.data
  }
  
  /**
   * 下单
   */
  async placeOrder(orderRequest: OrderRequest): Promise<Order> {
    const response = await apiClient.post<ApiResponse<Order>>(
      '/trading/orders',
      orderRequest
    )
    return response.data.data
  }
  
  /**
   * 撤单
   */
  async cancelOrder(orderId: string): Promise<void> {
    await apiClient.delete(`/trading/orders/${orderId}`)
  }
  
  /**
   * 修改订单
   */
  async modifyOrder(
    orderId: string, 
    updates: Pick<OrderRequest, 'quantity' | 'price'>
  ): Promise<Order> {
    const response = await apiClient.patch<ApiResponse<Order>>(
      `/trading/orders/${orderId}`,
      updates
    )
    return response.data.data
  }
  
  // ============= 策略相关API =============
  
  /**
   * 获取策略列表
   */
  async getStrategies(): Promise<Strategy[]> {
    const response = await apiClient.get<ApiResponse<Strategy[]>>('/strategies')
    return response.data.data
  }
  
  /**
   * 获取策略详情
   */
  async getStrategy(strategyId: string): Promise<Strategy> {
    const response = await apiClient.get<ApiResponse<Strategy>>(`/strategies/${strategyId}`)
    return response.data.data
  }
  
  /**
   * 激活策略
   */
  async activateStrategy(strategyId: string): Promise<void> {
    await apiClient.post(`/strategies/${strategyId}/activate`)
  }
  
  /**
   * 停用策略
   */
  async deactivateStrategy(strategyId: string): Promise<void> {
    await apiClient.post(`/strategies/${strategyId}/deactivate`)
  }
  
  /**
   * 获取交易信号
   */
  async getSignals(params?: {
    strategyId?: string
    symbol?: string
    startDate?: string
    endDate?: string
    page?: number
    pageSize?: number
  }): Promise<PaginatedResponse<TradingSignal>> {
    const response = await apiClient.get<ApiResponse<PaginatedResponse<TradingSignal>>>(
      '/strategies/signals',
      { params }
    )
    return response.data.data
  }
  
  // ============= 组合相关API =============
  
  /**
   * 获取组合概览
   */
  async getPortfolioOverview(): Promise<{
    totalValue: number
    availableCash: number
    totalCost: number
    totalPnl: number
    totalPnlPercent: number
    dayPnl: number
    dayPnlPercent: number
  }> {
    const response = await apiClient.get<ApiResponse<any>>('/portfolio/overview')
    return response.data.data
  }
  
  /**
   * 获取组合历史净值
   */
  async getPortfolioHistory(
    startDate?: string, 
    endDate?: string
  ): Promise<{ date: string; netValue: number; return: number }[]> {
    const response = await apiClient.get<ApiResponse<any[]>>(
      '/portfolio/history',
      { params: { startDate, endDate } }
    )
    return response.data.data
  }
  
  // ============= 风控相关API =============
  
  /**
   * 获取风险指标
   */
  async getRiskMetrics(): Promise<{
    var: number
    cvar: number
    beta: number
    volatility: number
    correlation: number
    concentration: number
  }> {
    const response = await apiClient.get<ApiResponse<any>>('/risk/metrics')
    return response.data.data
  }
  
  /**
   * 获取风险限额
   */
  async getRiskLimits(): Promise<{
    maxPositionRatio: number
    maxDailyLoss: number
    maxTotalLoss: number
    concentrationLimit: number
  }> {
    const response = await apiClient.get<ApiResponse<any>>('/risk/limits')
    return response.data.data
  }
}

// 导出单例实例
export const tradingAPI = new TradingAPI()