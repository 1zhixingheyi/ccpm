/**
 * 交易状态管理
 * 管理市场数据、持仓、订单、策略等核心交易状态
 */

import { create } from 'zustand'
import { subscribeWithSelector } from 'zustand/middleware'
import { MarketData, Position, Order, Trade, Strategy, OrderRequest, TradingSignal } from '../types'
import { tradingAPI } from '../services/api/trading'

interface TradingState {
  // ============= 市场数据状态 =============
  marketData: Record<string, MarketData>          // 实时行情数据
  selectedSymbol: string                          // 当前选中股票
  selectedPeriod: '1m' | '5m' | '15m' | '1h' | '1d' // 当前时间周期
  watchlist: string[]                             // 自选股列表
  
  // ============= 交易状态 =============
  positions: Position[]                           // 持仓列表
  orders: Order[]                                // 订单列表
  trades: Trade[]                                // 成交记录
  
  // ============= 策略状态 =============
  strategies: Strategy[]                          // 策略列表
  activeStrategies: string[]                     // 激活策略ID列表
  signals: TradingSignal[]                       // 交易信号
  
  // ============= 组合状态 =============
  totalValue: number                             // 总资产
  availableCash: number                          // 可用资金
  totalPnl: number                               // 总盈亏
  totalPnlPercent: number                        // 总盈亏比例
  
  // ============= 操作状态 =============
  isLoading: boolean
  error: string | null
  
  // ============= 市场数据操作 =============
  updateMarketData: (symbol: string, data: MarketData) => void
  setSelectedSymbol: (symbol: string) => void
  setSelectedPeriod: (period: '1m' | '5m' | '15m' | '1h' | '1d') => void
  addToWatchlist: (symbol: string) => void
  removeFromWatchlist: (symbol: string) => void
  
  // ============= 交易操作 =============
  placeOrder: (order: OrderRequest) => Promise<Order>
  cancelOrder: (orderId: string) => Promise<void>
  updateOrder: (order: Order) => void
  updatePosition: (position: Position) => void
  addTrade: (trade: Trade) => void
  
  // ============= 策略操作 =============
  loadStrategies: () => Promise<void>
  activateStrategy: (strategyId: string) => Promise<void>
  deactivateStrategy: (strategyId: string) => Promise<void>
  updateStrategy: (strategy: Strategy) => void
  addSignal: (signal: TradingSignal) => void
  
  // ============= 数据获取操作 =============
  refreshPositions: () => Promise<void>
  refreshOrders: () => Promise<void>
  refreshMarketData: () => Promise<void>
  
  // ============= 状态重置 =============
  clearError: () => void
  reset: () => void
}

export const useTradingStore = create<TradingState>()(
  subscribeWithSelector((set, get) => ({
    // ============= 初始状态 =============
    marketData: {},
    selectedSymbol: '000001.SZ', // 默认选择平安银行
    selectedPeriod: '1d',
    watchlist: ['000001.SZ', '600036.SH', '000002.SZ', '600519.SH'], // 默认自选股
    
    positions: [],
    orders: [],
    trades: [],
    
    strategies: [],
    activeStrategies: [],
    signals: [],
    
    totalValue: 0,
    availableCash: 0,
    totalPnl: 0,
    totalPnlPercent: 0,
    
    isLoading: false,
    error: null,
    
    // ============= 市场数据操作 =============
    updateMarketData: (symbol, data) =>
      set((state) => ({
        marketData: { ...state.marketData, [symbol]: data },
        error: null
      })),
      
    setSelectedSymbol: (symbol) =>
      set({ selectedSymbol: symbol, error: null }),
      
    setSelectedPeriod: (period) =>
      set({ selectedPeriod: period, error: null }),
      
    addToWatchlist: (symbol) =>
      set((state) => {
        if (!state.watchlist.includes(symbol)) {
          return { watchlist: [...state.watchlist, symbol] }
        }
        return state
      }),
      
    removeFromWatchlist: (symbol) =>
      set((state) => ({
        watchlist: state.watchlist.filter(s => s !== symbol)
      })),
    
    // ============= 交易操作 =============
    placeOrder: async (orderRequest) => {
      set({ isLoading: true, error: null })
      
      try {
        const order = await tradingAPI.placeOrder(orderRequest)
        
        set((state) => ({
          orders: [...state.orders, order],
          isLoading: false
        }))
        
        return order
        
      } catch (error) {
        set({ 
          isLoading: false, 
          error: error instanceof Error ? error.message : '下单失败' 
        })
        throw error
      }
    },
    
    cancelOrder: async (orderId) => {
      set({ isLoading: true, error: null })
      
      try {
        await tradingAPI.cancelOrder(orderId)
        
        set((state) => ({
          orders: state.orders.map(order =>
            order.id === orderId ? { ...order, status: 'cancelled' } : order
          ),
          isLoading: false
        }))
        
      } catch (error) {
        set({ 
          isLoading: false, 
          error: error instanceof Error ? error.message : '撤单失败' 
        })
        throw error
      }
    },
    
    updateOrder: (order) =>
      set((state) => ({
        orders: state.orders.map(o => o.id === order.id ? order : o)
      })),
      
    updatePosition: (position) =>
      set((state) => ({
        positions: state.positions.map(p =>
          p.symbol === position.symbol ? position : p
        )
      })),
      
    addTrade: (trade) =>
      set((state) => ({
        trades: [trade, ...state.trades].slice(0, 1000) // 保留最近1000条成交记录
      })),
    
    // ============= 策略操作 =============
    loadStrategies: async () => {
      set({ isLoading: true, error: null })
      
      try {
        const strategies = await tradingAPI.getStrategies()
        set({ strategies, isLoading: false })
        
      } catch (error) {
        set({ 
          isLoading: false, 
          error: error instanceof Error ? error.message : '加载策略失败' 
        })
      }
    },
    
    activateStrategy: async (strategyId) => {
      try {
        await tradingAPI.activateStrategy(strategyId)
        
        set((state) => ({
          activeStrategies: [...state.activeStrategies, strategyId],
          strategies: state.strategies.map(s =>
            s.id === strategyId ? { ...s, status: 'active' } : s
          )
        }))
        
      } catch (error) {
        set({ error: error instanceof Error ? error.message : '激活策略失败' })
        throw error
      }
    },
    
    deactivateStrategy: async (strategyId) => {
      try {
        await tradingAPI.deactivateStrategy(strategyId)
        
        set((state) => ({
          activeStrategies: state.activeStrategies.filter(id => id !== strategyId),
          strategies: state.strategies.map(s =>
            s.id === strategyId ? { ...s, status: 'inactive' } : s
          )
        }))
        
      } catch (error) {
        set({ error: error instanceof Error ? error.message : '停用策略失败' })
        throw error
      }
    },
    
    updateStrategy: (strategy) =>
      set((state) => ({
        strategies: state.strategies.map(s => s.id === strategy.id ? strategy : s)
      })),
      
    addSignal: (signal) =>
      set((state) => ({
        signals: [signal, ...state.signals].slice(0, 500) // 保留最近500个信号
      })),
    
    // ============= 数据刷新操作 =============
    refreshPositions: async () => {
      try {
        const positions = await tradingAPI.getPositions()
        set({ positions })
      } catch (error) {
        console.error('刷新持仓失败:', error)
      }
    },
    
    refreshOrders: async () => {
      try {
        const orders = await tradingAPI.getOrders()
        set({ orders })
      } catch (error) {
        console.error('刷新订单失败:', error)
      }
    },
    
    refreshMarketData: async () => {
      try {
        const { watchlist } = get()
        const marketDataPromises = watchlist.map(symbol => 
          tradingAPI.getMarketData(symbol)
        )
        
        const marketDataList = await Promise.all(marketDataPromises)
        const marketData: Record<string, MarketData> = {}
        
        marketDataList.forEach((data, index) => {
          if (data) {
            marketData[watchlist[index]] = data
          }
        })
        
        set({ marketData })
        
      } catch (error) {
        console.error('刷新行情数据失败:', error)
      }
    },
    
    // ============= 工具操作 =============
    clearError: () => set({ error: null }),
    
    reset: () => set({
      marketData: {},
      selectedSymbol: '000001.SZ',
      selectedPeriod: '1d',
      watchlist: ['000001.SZ', '600036.SH', '000002.SZ', '600519.SH'],
      positions: [],
      orders: [],
      trades: [],
      strategies: [],
      activeStrategies: [],
      signals: [],
      totalValue: 0,
      availableCash: 0,
      totalPnl: 0,
      totalPnlPercent: 0,
      isLoading: false,
      error: null
    })
  }))
)

// ============= 计算衍生状态的选择器 =============

// 获取当前选中股票的行情数据
export const useSelectedMarketData = () => {
  return useTradingStore((state) => {
    const { selectedSymbol, marketData } = state
    return marketData[selectedSymbol] || null
  })
}

// 获取持仓统计
export const usePositionStats = () => {
  return useTradingStore((state) => {
    const { positions } = state
    
    return {
      totalPositions: positions.length,
      totalValue: positions.reduce((sum, p) => sum + p.marketValue, 0),
      totalPnl: positions.reduce((sum, p) => sum + p.pnl, 0),
      profitablePositions: positions.filter(p => p.pnl > 0).length,
      losingPositions: positions.filter(p => p.pnl < 0).length
    }
  })
}

// 获取订单统计
export const useOrderStats = () => {
  return useTradingStore((state) => {
    const { orders } = state
    const today = new Date().toISOString().split('T')[0]
    const todayOrders = orders.filter(o => o.orderTime.startsWith(today))
    
    return {
      totalOrders: orders.length,
      todayOrders: todayOrders.length,
      pendingOrders: orders.filter(o => o.status === 'pending').length,
      filledOrders: orders.filter(o => o.status === 'filled').length,
      cancelledOrders: orders.filter(o => o.status === 'cancelled').length
    }
  })
}

// 获取策略统计
export const useStrategyStats = () => {
  return useTradingStore((state) => {
    const { strategies, activeStrategies } = state
    
    return {
      totalStrategies: strategies.length,
      activeCount: activeStrategies.length,
      inactiveCount: strategies.filter(s => s.status === 'inactive').length,
      errorCount: strategies.filter(s => s.status === 'error').length,
      avgPerformance: strategies.length > 0 
        ? strategies.reduce((sum, s) => sum + s.performance.totalReturn, 0) / strategies.length 
        : 0
    }
  })
}