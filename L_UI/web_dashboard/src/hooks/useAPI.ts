/**
 * API React Query Hooks
 * 基于React Query的API数据获取和缓存管理
 */

import { useQuery, useMutation, useQueryClient, UseQueryResult, UseMutationResult } from '@tanstack/react-query'
import { apiService } from '../services/api'
import { message } from 'antd'

// 查询键工厂
export const queryKeys = {
  // 市场数据
  marketData: (symbols: string[]) => ['market', 'data', ...symbols],
  historicalData: (symbol: string, period: string) => ['market', 'historical', symbol, period],
  orderBook: (symbol: string) => ['market', 'orderbook', symbol],
  
  // 交易数据
  orders: (filters: any) => ['trading', 'orders', filters],
  positions: () => ['trading', 'positions'],
  account: () => ['trading', 'account'],
  portfolio: () => ['portfolio', 'summary'],
  
  // 策略数据
  strategies: () => ['strategies'],
  strategy: (id: string) => ['strategies', id],
  strategyBacktest: (id: string) => ['strategies', id, 'backtest'],
  
  // 风险数据
  riskMetrics: () => ['risk', 'metrics'],
  riskLimits: () => ['risk', 'limits'],
  
  // 用户数据
  watchlist: () => ['user', 'watchlist'],
  marketSentiment: () => ['analysis', 'sentiment'],
  technicalAnalysis: (symbol: string) => ['analysis', 'technical', symbol],
  
  // 系统状态
  systemStatus: () => ['system', 'status'],
  systemHealth: () => ['system', 'health']
}

// 市场数据Hooks
export function useMarketDataAPI(symbols: string[], options = {}) {
  return useQuery({
    queryKey: queryKeys.marketData(symbols),
    queryFn: () => apiService.getMarketData(symbols),
    enabled: symbols.length > 0,
    refetchInterval: 1000, // 1秒刷新
    staleTime: 500,
    ...options
  })
}

export function useHistoricalData(symbol: string, period: string, start?: string, end?: string) {
  return useQuery({
    queryKey: [...queryKeys.historicalData(symbol, period), start, end],
    queryFn: () => apiService.getHistoricalData(symbol, period, start, end),
    enabled: !!symbol && !!period,
    staleTime: 30000, // 30秒缓存
  })
}

export function useOrderBook(symbol: string, depth: number = 10) {
  return useQuery({
    queryKey: [...queryKeys.orderBook(symbol), depth],
    queryFn: () => apiService.getOrderBook(symbol, depth),
    enabled: !!symbol,
    refetchInterval: 500, // 500ms刷新
  })
}

// 交易相关Hooks
export function useOrders(filters = {}) {
  return useQuery({
    queryKey: queryKeys.orders(filters),
    queryFn: () => apiService.getOrderHistory(filters),
    staleTime: 5000,
  })
}

export function usePositions() {
  return useQuery({
    queryKey: queryKeys.positions(),
    queryFn: () => apiService.getPositions(),
    refetchInterval: 2000, // 2秒刷新
  })
}

export function useAccountInfo() {
  return useQuery({
    queryKey: queryKeys.account(),
    queryFn: () => apiService.getAccountInfo(),
    refetchInterval: 5000, // 5秒刷新
  })
}

export function usePortfolioSummary() {
  return useQuery({
    queryKey: queryKeys.portfolio(),
    queryFn: () => apiService.getPortfolioSummary(),
    refetchInterval: 3000, // 3秒刷新
  })
}

// 交易操作Mutations
export function usePlaceOrder() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: apiService.placeOrder.bind(apiService),
    onSuccess: (data) => {
      message.success('订单提交成功')
      // 刷新相关数据
      queryClient.invalidateQueries({ queryKey: ['trading'] })
      queryClient.invalidateQueries({ queryKey: ['portfolio'] })
    },
    onError: (error: any) => {
      message.error(`订单提交失败: ${error.response?.data?.error?.message || error.message}`)
    }
  })
}

export function useCancelOrder() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: apiService.cancelOrder.bind(apiService),
    onSuccess: () => {
      message.success('订单取消成功')
      queryClient.invalidateQueries({ queryKey: ['trading'] })
    },
    onError: (error: any) => {
      message.error(`订单取消失败: ${error.response?.data?.error?.message || error.message}`)
    }
  })
}

// 策略相关Hooks
export function useStrategies() {
  return useQuery({
    queryKey: queryKeys.strategies(),
    queryFn: () => apiService.getStrategies(),
    staleTime: 30000, // 30秒缓存
  })
}

export function useStrategy(id: string) {
  return useQuery({
    queryKey: queryKeys.strategy(id),
    queryFn: () => apiService.getStrategies().then(data => data.find((s: any) => s.id === id)),
    enabled: !!id,
  })
}

export function useCreateStrategy() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: apiService.createStrategy.bind(apiService),
    onSuccess: () => {
      message.success('策略创建成功')
      queryClient.invalidateQueries({ queryKey: queryKeys.strategies() })
    },
    onError: (error: any) => {
      message.error(`策略创建失败: ${error.response?.data?.error?.message || error.message}`)
    }
  })
}

export function useUpdateStrategy() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: ({ id, updates }: { id: string; updates: any }) => 
      apiService.updateStrategy(id, updates),
    onSuccess: () => {
      message.success('策略更新成功')
      queryClient.invalidateQueries({ queryKey: queryKeys.strategies() })
    },
    onError: (error: any) => {
      message.error(`策略更新失败: ${error.response?.data?.error?.message || error.message}`)
    }
  })
}

export function useDeleteStrategy() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: apiService.deleteStrategy.bind(apiService),
    onSuccess: () => {
      message.success('策略删除成功')
      queryClient.invalidateQueries({ queryKey: queryKeys.strategies() })
    },
    onError: (error: any) => {
      message.error(`策略删除失败: ${error.response?.data?.error?.message || error.message}`)
    }
  })
}

export function useStrategyBacktest(id: string) {
  return useMutation({
    mutationFn: (params: {
      start_date: string
      end_date: string
      initial_capital: number
    }) => apiService.getStrategyBacktest(id, params),
    onError: (error: any) => {
      message.error(`回测失败: ${error.response?.data?.error?.message || error.message}`)
    }
  })
}

// 风险管理Hooks
export function useRiskMetrics() {
  return useQuery({
    queryKey: queryKeys.riskMetrics(),
    queryFn: () => apiService.getRiskMetrics(),
    refetchInterval: 5000, // 5秒刷新
  })
}

export function useRiskLimits() {
  return useQuery({
    queryKey: queryKeys.riskLimits(),
    queryFn: () => apiService.getRiskLimits(),
  })
}

export function useUpdateRiskLimits() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: apiService.updateRiskLimits.bind(apiService),
    onSuccess: () => {
      message.success('风险限制更新成功')
      queryClient.invalidateQueries({ queryKey: queryKeys.riskLimits() })
    },
    onError: (error: any) => {
      message.error(`风险限制更新失败: ${error.response?.data?.error?.message || error.message}`)
    }
  })
}

// 用户数据Hooks
export function useWatchlist() {
  return useQuery({
    queryKey: queryKeys.watchlist(),
    queryFn: () => apiService.getWatchlist(),
    staleTime: 10000, // 10秒缓存
  })
}

export function useUpdateWatchlist() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: (symbols: string[]) => apiService.updateWatchlist(symbols),
    onSuccess: () => {
      message.success('自选股更新成功')
      queryClient.invalidateQueries({ queryKey: queryKeys.watchlist() })
    },
    onError: (error: any) => {
      message.error(`自选股更新失败: ${error.response?.data?.error?.message || error.message}`)
    }
  })
}

export function useMarketSentiment() {
  return useQuery({
    queryKey: queryKeys.marketSentiment(),
    queryFn: () => apiService.getMarketSentiment(),
    refetchInterval: 10000, // 10秒刷新
    staleTime: 5000,
  })
}

export function useTechnicalAnalysis(symbol: string, indicators: string[] = []) {
  return useQuery({
    queryKey: [...queryKeys.technicalAnalysis(symbol), ...indicators],
    queryFn: () => apiService.getTechnicalAnalysis(symbol, indicators),
    enabled: !!symbol && indicators.length > 0,
    staleTime: 10000, // 10秒缓存
  })
}

// 系统状态Hooks
export function useSystemStatus() {
  return useQuery({
    queryKey: queryKeys.systemStatus(),
    queryFn: () => apiService.getSystemStatus(),
    refetchInterval: 3000, // 3秒刷新
  })
}

export function useSystemHealth() {
  return useQuery({
    queryKey: queryKeys.systemHealth(),
    queryFn: () => apiService.getSystemHealth(),
    refetchInterval: 5000, // 5秒刷新
  })
}

// 组合数据Hook - 适用于Dashboard页面
export function useDashboardAPI() {
  const positions = usePositions()
  const account = useAccountInfo()
  const portfolio = usePortfolioSummary()
  const riskMetrics = useRiskMetrics()
  const systemHealth = useSystemHealth()
  const watchlist = useWatchlist()

  const isLoading = 
    positions.isLoading || 
    account.isLoading || 
    portfolio.isLoading || 
    riskMetrics.isLoading ||
    systemHealth.isLoading ||
    watchlist.isLoading

  const error = 
    positions.error || 
    account.error || 
    portfolio.error || 
    riskMetrics.error ||
    systemHealth.error ||
    watchlist.error

  return {
    data: {
      positions: positions.data,
      account: account.data,
      portfolio: portfolio.data,
      riskMetrics: riskMetrics.data,
      systemHealth: systemHealth.data,
      watchlist: watchlist.data
    },
    isLoading,
    error,
    refetch: () => {
      positions.refetch()
      account.refetch()
      portfolio.refetch()
      riskMetrics.refetch()
      systemHealth.refetch()
      watchlist.refetch()
    }
  }
}