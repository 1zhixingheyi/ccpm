/**
 * React Hooks统一导出
 * 提供完整的数据获取和状态管理能力
 */

// WebSocket实时数据Hooks
export {
  useWebSocketSubscription,
  useMarketData,
  useOrderUpdates,
  usePositionUpdates,
  useStrategySignals,
  useSystemAlerts,
  useWebSocketStatus,
  useDashboardData
} from './useWebSocket'

// Gateway API数据Hooks
export {
  useMarketDataAPI,
  useHistoricalData,
  useOrderBook,
  useOrders,
  usePositions,
  useAccountInfo,
  usePortfolioSummary,
  usePlaceOrder,
  useCancelOrder,
  useStrategies,
  useStrategy,
  useCreateStrategy,
  useUpdateStrategy,
  useDeleteStrategy,
  useStrategyBacktest,
  useRiskMetrics,
  useRiskLimits,
  useUpdateRiskLimits,
  useWatchlist,
  useUpdateWatchlist,
  useMarketSentiment,
  useTechnicalAnalysis,
  useSystemStatus,
  useSystemHealth,
  useDashboardAPI,
  queryKeys
} from './useAPI'